"""Run from the Pixhawk repository through tools_ci. Use --publish for a new release."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
from urllib.request import Request, urlopen

REPO = 'departures-mil/pixhawk-log-analiz'
OWNER, PROJECT = REPO.split('/')
APP = 'pixhawk-log-analiz'
MODEL = 'zai-org/glm-4.7-flash'
LM_STUDIO = 'http://127.0.0.1:1234/v1/chat/completions'
RELEASE = 'https://github.com/' + REPO + '/releases'


def command(*args):
    flags = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
    return subprocess.check_output(args, encoding='utf-8', creationflags=flags).strip()


def ask_model(publish, version, previous):
    expected = ['publish', 'verify_manifest', 'test_update'] if publish else ['verify_manifest', 'test_update']
    payload = {
        'model': MODEL, 'temperature': 0, 'max_tokens': 2048,
        'chat_template_kwargs': {'enable_thinking': False},
        'messages': [
            {'role': 'system', 'content': 'You select release actions. Respond with one JSON object with an actions array. Never generate commands or explanatory prose.'},
            {'role': 'user', 'content': f'Pixhawk Log Analiz {previous} → {version}. Authorized actions in dependency order: {json.dumps(expected)}. Return these actions once each, in order.'},
        ],
    }
    request = Request(LM_STUDIO, data=json.dumps(payload).encode('utf-8'), headers={'Content-Type': 'application/json'})
    with urlopen(request, timeout=240) as response:
        message = json.load(response)['choices'][0]['message']['content']
    message = message.strip()
    fenced = re.fullmatch(r'```(?:json)?\s*(.*?)\s*```', message, re.DOTALL | re.IGNORECASE)
    result = json.loads(fenced[1] if fenced else message)
    if result != {'actions': expected}:
        raise ValueError('GLM geçerli yayın adımlarını doğrulamadı.')
    print(f'{MODEL} · {", ".join(result["actions"])}', flush=True)
    return result['actions']


def current_manifest(updater):
    cfg = {'owner': OWNER, 'repo': PROJECT}
    with updater.default_open(updater.manifest_url(cfg)) as response:
        return json.load(response)


def publish_release(version):
    head = command('git', 'rev-parse', 'HEAD')
    branch = command('git', 'branch', '--show-current')
    remote = command('git', 'remote', 'get-url', 'origin')
    if branch != 'main' or remote not in (f'https://github.com/{REPO}.git', f'git@github.com:{REPO}.git'):
        raise ValueError('Gerçek yayın için Pixhawk deposunun main dalı gerekli.')
    if command('git', 'diff', '--cached', '--name-only'):
        raise ValueError('Yayın öncesi Git hazırlama alanı boş olmalı.')
    remote_head = command('git', 'ls-remote', 'origin', 'refs/heads/main').split()[0]
    if remote_head != head:
        command('git', 'push', 'origin', 'HEAD:main')
    else:
        existing = json.loads(command('gh', '-R', REPO, 'run', 'list', '--workflow', 'release.yml',
                                      '--commit', head, '--branch', 'main', '--limit', '10', '--json', 'status,conclusion'))
        if not any(run['status'] != 'completed' or run['conclusion'] == 'success' for run in existing):
            command('gh', '-R', REPO, 'workflow', 'run', 'release.yml', '--ref', 'main')
    print(f'Yayın hattı · {head[:12]} · v{version}', flush=True)
    deadline = time.monotonic() + 1800
    while time.monotonic() < deadline:
        try:
            runs = json.loads(command('gh', '-R', REPO, 'run', 'list', '--workflow', 'release.yml', '--commit', head,
                                      '--branch', 'main', '--limit', '5', '--json', 'databaseId,status,conclusion,url'))
        except subprocess.CalledProcessError:
            time.sleep(20)
            continue
        if runs:
            run = runs[0]
            if run['status'] == 'completed':
                if run['conclusion'] != 'success':
                    raise RuntimeError(f'Yayın hattı: {run["conclusion"]} · {run["url"]}')
                return run['url']
        time.sleep(20)
    raise TimeoutError('Yayın hattı 30 dakika içinde tamamlanmadı.')


def test_update(updater, version, previous):
    from fccore import storage

    storage.use()  # No changes to the real application's settings.
    with tempfile.TemporaryDirectory(prefix='pixhawk-update-test-') as scratch:
        folder = Path(scratch)
        app_dir = folder / 'app'
        app_dir.mkdir()
        exe = app_dir / 'PixhawkLogAnaliz.exe'
        client = updater.Updater(owner=OWNER, repo=PROJECT, app=APP, version=previous,
                                 app_dir=str(app_dir), exe=str(exe), staging=str(folder / 'staging'),
                                 can_update=True, keep_base=False)
        result = client.check()
        if not result or result['version'] != version:
            raise RuntimeError('Güncelleyici hedef sürümü görmedi.')
        if result['mode'] == 'patch':
            old_url = f'{RELEASE}/download/v{previous}/latest.json'
            with updater.default_open(old_url) as response:
                base_entry = json.load(response)['assets']['win-app']
            base_url = updater.asset_url(client.cfg, previous, base_entry['file'])
            base = folder / 'old.zip'
            client.download({**base_entry, 'url': base_url}, str(base), 'full')
            storage.set('update.base', {'version': previous, 'channel': 'win-app', 'path': str(base)})
        mode = client.run(deferred=True)
        staged = app_dir.with_name('app.new') / exe.name
        if mode not in ('patch', 'full') or not staged.is_file():
            raise RuntimeError('Güncelleme test klasöründe hazırlanamadı.')
        print(f'Güncelleme doğrulandı · {previous} → {version} · {mode}', flush=True)
        return mode


def main():
    parser = argparse.ArgumentParser(description='LM Studio GLM ile Pixhawk yayın ve güncelleme testi')
    parser.add_argument('--publish', action='store_true', help='main dalından gerçek GitHub yayını')
    parser.add_argument('--previous', help='güncelleme testi için önceki sürüm')
    parser.add_argument('--report', type=Path, help='JSON sonuç dosyası')
    args = parser.parse_args()
    repo = Path(__file__).resolve().parents[1]
    os.chdir(repo)
    sys.path.insert(0, str(repo))
    from app.version import VERSION
    from fccore import updater

    current = current_manifest(updater)
    if args.publish and updater.cmp(VERSION, current['version']) <= 0:
        raise ValueError(f'Yayın numarası mevcut {current["version"]} sürümünden büyük olmalı.')
    if args.publish and command('git', 'show', 'HEAD:app/version.py') != (repo / 'app' / 'version.py').read_text(encoding='utf-8').strip():
        raise ValueError('Sürüm dosyası önce commit edilmeli.')
    version = VERSION if args.publish else current['version']
    previous = args.previous
    if not previous:
        if args.publish:
            previous = current['version']
        else:
            tags = json.loads(command('gh', '-R', REPO, 'release', 'list', '--limit', '30', '--json', 'tagName,isDraft,isPrerelease'))
            previous = next((updater.norm_ver(row['tagName']) for row in tags
                             if not row['isDraft'] and not row['isPrerelease'] and updater.parse(row['tagName'])
                             and updater.cmp(row['tagName'], version) < 0), None)
    if not previous or not updater.parse(previous) or updater.cmp(previous, version) >= 0:
        raise ValueError('Test için hedeften daha eski bir sürüm belirtin.')
    report = {'model': MODEL, 'version': version, 'previous': previous, 'release': f'{RELEASE}/tag/v{version}'}
    for action in ask_model(args.publish, version, previous):
        if action == 'publish':
            report['workflow'] = publish_release(version)
        elif action == 'verify_manifest':
            for attempt in range(12):
                try:
                    if current_manifest(updater)['version'] == version:
                        break
                except updater.UpdateError:
                    pass
                time.sleep(10)
            else:
                raise RuntimeError('Güncelleme adresi yeni sürümü göstermiyor.')
        elif action == 'test_update':
            report['update'] = test_update(updater, version, previous)
    if args.report:
        args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(report['release'], flush=True)


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        sys.exit(str(error))
