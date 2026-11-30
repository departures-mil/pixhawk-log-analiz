# ArduRover gerçek log ölçümü

Kaynak: discuss.ardupilot.org Rover/Boat konuları, ArduPilot GitHub issue'ları, açık GitHub depoları ve Zenodo veri setleri · Tarih: 2026-11-30 01:37 · Ölçülen Rover logu: 102 (kaza 0, sorunlu 88, normal 14); okunamayan 0, Rover olmayan 150.

Etiketler uzman yanıtları elle okunarak yazıldı (tools_data/crashbench/labels_rover.json). SITL/simülasyon ve tezgâh logları ölçüm dışıdır.

| Ölçüt | Değer |
|---|---|
| Genel doğruluk (sorunlu ↔ normal) | %68 |
| Sorunlu sürüşü yakalama (duyarlılık) | %62 (55/88) |
| Normal sürüşü doğru tanıma (özgüllük) | %100 (14/14) |
| Kaza loglarında yakalama | 0/0 (kesin 'kaza' kararı 0) |
| Normal logda yanlış 'kaza' kararı | 0 |
| Kök neden uyumu (ana neden) | %24 (20/85) |
| Kök neden uyumu (ana veya ikincil) | %31 (26/85) |

## Ölçüm geçmişi

| Tarih | Etiket | Log | Doğruluk | Duyarlılık | Özgüllük | Kök neden |
|---|---|---|---|---|---|---|
| 2026-11-29 17:52 | blind | 78 | %49 | %40 | %100 | %16 |
| 2026-11-29 18:04 | v1.1.24 | 81 | %67 | %60 | %100 | %22 |
| 2026-11-29 21:02 | blind | 93 | %71 | %66 | %100 | %24 |
| 2026-11-30 01:34 | blind | 102 | %68 | %62 | %100 | %24 |
| 2026-11-30 01:37 | v1.1.25 | 102 | %68 | %62 | %100 | %24 |

## Log listesi

| Konu | Çerçeve | Etiket | Program | Kök neden (program) | Kök neden (uzman) | Süre |
|---|---|---|---|---|---|---|
| [ArduRover 4.5.4 Boat Loiter Problems](https://discuss.ardupilot.org/t/ardurover-4-5-4-boat-loiter-problems/124046) | boat | incident | ✅ crash | compass | setup | 292 sn |
| [Rover Can't Find Waypoints Easily- It Wanders Toward Each One](https://discuss.ardupilot.org/t/rover-cant-find-waypoints-easily-it-wanders-toward-each-one/137070) | ackermann | incident | ✅ crash | steering | steering | 8631 sn |
| [Arduboat problem LOITER](https://discuss.ardupilot.org/t/arduboat-problem-loiter/83578) | boat | incident | ✅ crash | setup | setup | 919 sn |
| [Waypoint navigation suddenly stopped](https://discuss.ardupilot.org/t/waypoint-navigation-suddenly-stopped/10005) | ackermann | incident | ✅ incident | compass | - | 7579 sn |
| [Help to adjust the PIDs of a long Rover](https://discuss.ardupilot.org/t/help-to-adjust-the-pids-of-a-long-rover/105476) | ackermann | incident | ✅ incident | compass | compass | 420 sn |
| [Got kicked out of Acro Mode during turn rate tuning. Need help](https://discuss.ardupilot.org/t/got-kicked-out-of-acro-mode-during-turn-rate-tuning-need-help/111248) | boat | incident | ✅ incident | stuck | - | 1074 sn |
| [Large Rover 4.4 Over Steer](https://discuss.ardupilot.org/t/large-rover-4-4-over-steer/111797) | boat | incident | ❌ incident | unknown | setup | 418 sn |
| [Large rover Not Following Track in Auto and Guided Mode](https://discuss.ardupilot.org/t/large-rover-not-following-track-in-auto-and-guided-mode/116982) | skid | incident | ✅ incident | ekf | setup | 45 sn |
| [Rover 4.5.3 Beta1 Large Rover Boat Testing](https://discuss.ardupilot.org/t/rover-4-5-3-beta1-large-rover-boat-testing/118206) | boat | incident | ✅ incident | compass | steering | 1264 sn |
| [Waterjet boat behaving strangely when in auto mode](https://discuss.ardupilot.org/t/waterjet-boat-behaving-strangely-when-in-auto-mode/119647) | boat | incident | ✅ incident | setup | setup | 5568 sn |
| [Large Slow boat, need help understanding DesLatAcc](https://discuss.ardupilot.org/t/large-slow-boat-need-help-understanding-deslatacc/120496) | boat | incident | ✅ incident | ekf | steering | 4457 sn |
| [Mission navigation exhibits strange behavior at waypoints](https://discuss.ardupilot.org/t/mission-navigation-exhibits-strange-behavior-at-waypoints/121599) | skid | incident | ✅ incident | ekf | nav | 4670 sn |
| [FC output issue](https://discuss.ardupilot.org/t/fc-output-issue/122759) | skid | incident | ✅ incident | ekf | setup | 197 sn |
| [Mower Rover Drives Opposite / Eratically?](https://discuss.ardupilot.org/t/mower-rover-drives-opposite-eratically/126416) | skid | incident | ✅ incident | setup | setup | 58 sn |
| [Problem with mission and auto mode](https://discuss.ardupilot.org/t/problem-with-mission-and-auto-mode/129748) | skid | incident | ✅ incident | ekf | - | 140 sn |
| [EKF3 Failsafe problem](https://discuss.ardupilot.org/t/ekf3-failsafe-problem/132480) | skid | incident | ✅ incident | ekf | ekf | 334 sn |
| [PID tuning of a skid steering catamaran autonomous boat](https://discuss.ardupilot.org/t/pid-tuning-of-a-skid-steering-catamaran-autonomous-boat/134010) | boat | incident | ✅ incident | ekf | steering | 2847 sn |
| [Unhealthy AHRS keeps happenning and got clear repeatedly](https://discuss.ardupilot.org/t/unhealthy-ahrs-keeps-happenning-and-got-clear-repeatedly/134782) | skid | incident | ✅ incident | ekf | ekf | 1050 sn |
| [Unusual manual behavior](https://discuss.ardupilot.org/t/unusual-manual-behavior/135403) | boat | incident | ✅ incident | compass | setup | 4451 sn |
| [Rover only pivots after compass calibration — no forward/back throttle](https://discuss.ardupilot.org/t/rover-only-pivots-after-compass-calibration-no-forward-back-throttle-response/140001) | balancebot | incident | ✅ incident | setup | setup | 401 sn |
| [The rover uses RTK*2. When in autonomous mode, it cannot follow the pr](https://discuss.ardupilot.org/t/the-rover-uses-rtk-2-when-in-autonomous-mode-it-cannot-follow-the-preset-route/141115) | skid | incident | ✅ incident | setup | nav | 1930 sn |
| [Waypoint navigation problem, what’s causing this?](https://discuss.ardupilot.org/t/waypoint-navigation-problem-what-s-causing-this/32956) | skid | incident | ✅ incident | compass | steering | 4029 sn |
| [Can the ship reverse in manual mode?](https://discuss.ardupilot.org/t/can-the-ship-reverse-in-manual-mode/33061) | skid | incident | ✅ incident | stuck | setup | 65 sn |
| [Help Object Avoidance TF02](https://discuss.ardupilot.org/t/help-object-avoidance-tf02/38393) | ackermann | incident | ✅ incident | steering | steering | 292 sn |
| [ROS cmd_vel not keeping Rover at Constant Velocity](https://discuss.ardupilot.org/t/ros-cmd-vel-not-keeping-rover-at-constant-velocity/38423) | ackermann | incident | ✅ incident | setup | setup | 76 sn |
| [[Solved] Separate Steering and Throttle boat's navigation problem](https://discuss.ardupilot.org/t/solved-separate-steering-and-throttle-boats-navigation-problem/42695) | boat | incident | ✅ incident | compass | steering | 1952 sn |
| [Boat vector steering not working in auto mode](https://discuss.ardupilot.org/t/boat-vector-steering-not-working-in-auto-mode/43286) | boat | incident | ✅ incident | control | setup | 18 sn |
| [Omni-X motor issues](https://discuss.ardupilot.org/t/omni-x-motor-issues/44828) | boat | incident | ❌ incident | unknown | setup | 72 sn |
| [About PIVOT turn to reverse direction then turn to next WP](https://discuss.ardupilot.org/t/about-pivot-turn-to-reverse-direction-then-turn-to-next-wp/45275) | skid | incident | ✅ incident | stuck | nav | 290 sn |
| [Tuning Issue with Standard (non-pivot) Steering](https://discuss.ardupilot.org/t/tuning-issue-with-standard-non-pivot-steering/45423) | skid | incident | ❌ incident | unknown | nav | 266 sn |
| [Reversing the roll channel disables throttle control](https://discuss.ardupilot.org/t/reversing-the-roll-channel-disables-throttle-control/45907) | skid | incident | ✅ incident | control | setup | 681 sn |
| [Big OmniX boat spins in circles in auto mode](https://discuss.ardupilot.org/t/big-omnix-boat-spins-in-circles-in-auto-mode/52855) | boat | incident | ✅ incident | setup | steering | 4915 sn |
| [Can't Set into Auto with GPS lock](https://discuss.ardupilot.org/t/cant-set-into-auto-with-gps-lock/55065) | ackermann | incident | ✅ incident | compass | ekf | 979 sn |
| [Skid-steering rover spins (toiletbowling) in auto, works great in manu](https://discuss.ardupilot.org/t/skid-steering-rover-spins-toiletbowling-in-auto-works-great-in-manual/56900) | skid | incident | ✅ incident | nav | setup | 655 sn |
| [Log parameters and Sik radio Issues](https://discuss.ardupilot.org/t/log-parameters-and-sik-radio-issues/58913) | boat | incident | ✅ incident | nav | radio | 456 sn |
| [Ardurover Traxxas Nav Tuning](https://discuss.ardupilot.org/t/ardurover-traxxas-nav-tuning/62498) | ackermann | incident | ✅ incident | nav | nav | 95 sn |
| [Rover EKF3 yaw inconsistent](https://discuss.ardupilot.org/t/rover-ekf3-yaw-inconsistent/64496) | skid | incident | ✅ incident | ekf | compass | 113 sn |
| [Guided mode goes wrong after running for a while](https://discuss.ardupilot.org/t/guided-mode-goes-wrong-after-running-for-a-while/66869) | skid | incident | ✅ incident | control | ekf | 659 sn |
| [Obstacle avoidance not working properly](https://discuss.ardupilot.org/t/obstacle-avoidance-not-working-properly/70383) | skid | incident | ✅ incident | gps | stuck | 133 sn |
| [Why doesn't my rover stop? (log included 4.0 and 4.1) the PRX data see](https://discuss.ardupilot.org/t/why-doesnt-my-rover-stop-log-included-4-0-and-4-1-the-prx-data-seem-to-have-disappeared-in-the-beta-4-1-data-flash-log/70692) | skid | incident | ✅ incident | gps | stuck | 133 sn |
| [Boat - Long Range Trip](https://discuss.ardupilot.org/t/boat-long-range-trip/71297) | boat | incident | ✅ incident | compass | control | 5049 sn |
| [Dataflash log partial missing / EKF2 IMU mag ground anomaly, yaw reali](https://discuss.ardupilot.org/t/dataflash-log-partial-missing-ekf2-imu-mag-ground-anomaly-yaw-realigned/72305) | boat | incident | ✅ incident | compass | compass | 6670 sn |
| [Rover only intermittently accepting GPS data](https://discuss.ardupilot.org/t/rover-only-intermittently-accepting-gps-data/73378) | boat | incident | ✅ incident | gps | gps | 2282 sn |
| [Rc channel output does not match rc channel in (acro mode problem)](https://discuss.ardupilot.org/t/rc-channel-output-does-not-match-rc-channel-in-acro-mode-problem/73934) | boat | incident | ✅ incident | setup | setup | 391 sn |
| [SF45/B LIDAR Problems](https://discuss.ardupilot.org/t/sf45-b-lidar-problems/75843) | ackermann | incident | ✅ incident | compass | steering | 876 sn |
| [Rover Overshoots Waypoints Before Reversing in Auto Mode](https://discuss.ardupilot.org/t/rover-overshoots-waypoints-before-reversing-in-auto-mode/76388) | boat | incident | ✅ incident | control | setup | 6494 sn |
| [ArduRover stops randomly in middle of mission with 32 waypoints](https://discuss.ardupilot.org/t/ardurover-stops-randomly-in-middle-of-mission-with-32-waypoints/78864) | skid | incident | ✅ incident | steering | stuck | 64 sn |
| [No motor / servo output on Pixhawk 4 w/ PM07 board](https://discuss.ardupilot.org/t/no-motor-servo-output-on-pixhawk-4-w-pm07-board/79024) | ackermann | incident | ✅ incident | setup | setup | 15 sn |
| [ArduRover-4.2 doesn't do skid steer in Auto mode](https://discuss.ardupilot.org/t/ardurover-4-2-doesnt-do-skid-steer-in-auto-mode/87543) | skid | incident | ✅ incident | ekf | setup | 1216 sn |
| [Rover 4.2 can't go forward after U-turn](https://discuss.ardupilot.org/t/rover-4-2-cant-go-forward-after-u-turn/89839) | skid | incident | ✅ incident | compass | nav | 14314 sn |
| [One side motor can't climb, it loses power](https://discuss.ardupilot.org/t/one-side-motor-cant-climb-it-loses-power/90314) | skid | incident | ✅ incident | compass | motor | 746 sn |
| [Waypoint tuning help needed for Skid Steering Boat](https://discuss.ardupilot.org/t/waypoint-tuning-help-needed-for-skid-steering-boat/99309) | boat | incident | ✅ incident | compass | steering | 23398 sn |
| [Rover: Different heading for throttle forward\reverse and arm\dearm.](https://github.com/ArduPilot/ardupilot/issues/7206) | skid | incident | ✅ incident | compass | compass | 164 sn |
| [Release Rover-4.4 as stable OK? #10](https://discuss.ardupilot.org/t/release-rover-4-4-as-stable-ok/106080/10) | ackermann | incident | ✅ incident | pilot | control | 409 sn |
| [Release Rover-4.4 as stable OK? #11](https://discuss.ardupilot.org/t/release-rover-4-4-as-stable-ok/106080/11) | ackermann | incident | ✅ incident | pilot | setup | 580 sn |
| [Rover-4.4.0-beta8 release #3](https://discuss.ardupilot.org/t/rover-4-4-0-beta8-release/107743/3) | ackermann | incident | ✅ incident | gps | setup | 220 sn |
| [Rover-4.4.0-beta11 available for beta testing -- perhaps the last beta](https://discuss.ardupilot.org/t/rover-4-4-0-beta11-available-for-beta-testing-perhaps-the-last-beta-before-a-stable-release/110137/18) | boat | incident | ✅ incident | ekf | ekf | 129 sn |
| [Rover-4.6.0-beta1 is available for beta testing! #15](https://discuss.ardupilot.org/t/rover-4-6-0-beta1-is-available-for-beta-testing/126296/15) | ackermann | incident | ✅ incident | setup | gps | 44 sn |
| [No Servo Output on Skid Steer Rover](https://discuss.ardupilot.org/t/no-servo-output-on-skid-steer-rover/108613) | skid | incident | ❌ noflight | - | setup | 32 sn |
| [Does ArduRover support AKM Rover and how to configure？](https://discuss.ardupilot.org/t/does-ardurover-support-akm-rover-and-how-to-configure/118061) | skid | incident | ❌ noflight | - | setup | 71 sn |
| [DShot reverse inverted](https://discuss.ardupilot.org/t/dshot-reverse-inverted/120439) | boat | incident | ❌ noflight | - | setup | 56 sn |
| [ArduBoat (ArduRover) Skips WP passing nearby but without entering](https://discuss.ardupilot.org/t/arduboat-ardurover-skips-wp-passing-nearby-but-without-entering/12242) | ackermann | incident | ❌ noflight | - | nav | 766 sn |
| [Rover 3 weeks into failing to get the rover to follow track](https://discuss.ardupilot.org/t/rover-3-weeks-into-failing-to-get-the-rover-to-follow-track/122938) | ackermann | incident | ❌ noflight | - | setup | 14 sn |
| [ArduBoat Troubleshooting - not quite following mission path](https://discuss.ardupilot.org/t/arduboat-troubleshooting-not-quite-following-mission-path/12302) | ackermann | incident | ❌ noflight | - | nav | 212 sn |
| [Rover - acro mode shaking](https://discuss.ardupilot.org/t/rover-acro-mode-shaking/126586) | skid | incident | ❌ noflight | - | setup | 1513 sn |
| [Can't turn in Auto?](https://discuss.ardupilot.org/t/cant-turn-in-auto/14544) | ackermann | incident | ❌ noflight | - | steering | 90 sn |
| [Skidsteering is behaving strange](https://discuss.ardupilot.org/t/skidsteering-is-behaving-strange/21132) | skid | incident | ❌ noflight | - | setup | 122 sn |
| [Rover Cross Tracker error](https://discuss.ardupilot.org/t/rover-cross-tracker-error/25627) | skid | incident | ❌ noflight | - | steering | 197 sn |
| [Rover did not enter in auto mode](https://discuss.ardupilot.org/t/rover-did-not-enter-in-auto-mode/36466) | ackermann | incident | ❌ noflight | - | setup | 313 sn |
| [Blade Boat support](https://discuss.ardupilot.org/t/blade-boat-support/43381) | boat | incident | ❌ noflight | - | stuck | 34 sn |
| [Flight mode change failed - GPS fail](https://discuss.ardupilot.org/t/flight-mode-change-failed-gps-fail/53493) | ackermann | incident | ❌ noflight | - | ekf | 3107 sn |
| [GPS_YAW cannot be used](https://discuss.ardupilot.org/t/gps-yaw-cannot-be-used/83175) | skid | incident | ❌ noflight | - | gps | 65 sn |
| [Mixed Inputs with Roll/Throttle on steering](https://discuss.ardupilot.org/t/mixed-inputs-with-roll-throttle-on-steering/98420) | ackermann | incident | ❌ noflight | - | setup | 14 sn |
| [Rover-4.4.0-beta11 available for beta testing -- perhaps the last beta](https://discuss.ardupilot.org/t/rover-4-4-0-beta11-available-for-beta-testing-perhaps-the-last-beta-before-a-stable-release/110137/12) | boat | incident | ❌ noflight | - | setup | 247 sn |
| [Servo output issues](https://discuss.ardupilot.org/t/servo-output-issues/108155) | boat | incident | ❌ normal | - | motor | 327 sn |
| [Drunk sailor error](https://discuss.ardupilot.org/t/drunk-sailor-error/108949) | boat | incident | ❌ normal | - | ekf | 747 sn |
| [Rover 4.5.2 Large Raft tuning help](https://discuss.ardupilot.org/t/rover-4-5-2-large-raft-tuning-help/119908) | boat | incident | ❌ normal | - | steering | 1189 sn |
| [Rover 4.5.4 WP_RADIUS](https://discuss.ardupilot.org/t/rover-4-5-4-wp-radius/120165) | boat | incident | ❌ normal | - | nav | 2334 sn |
| [Need a liitle help to tune my rover](https://discuss.ardupilot.org/t/need-a-liitle-help-to-tune-my-rover/120770) | ackermann | incident | ❌ normal | - | setup | 2812 sn |
| [Ardurover don't run both engines](https://discuss.ardupilot.org/t/ardurover-dont-run-both-engines/13532) | ackermann | incident | ❌ normal | - | setup | 260 sn |
| [Ardurover steering issues](https://discuss.ardupilot.org/t/ardurover-steering-issues/143425) | ackermann | incident | ❌ normal | - | setup | 221 sn |
| [Servos constantly moving forwards, even when stopped](https://discuss.ardupilot.org/t/servos-constantly-moving-forwards-even-when-stopped/44372) | skid | incident | ❌ normal | - | setup | 41 sn |
| [Rover Spins in Auto Mode](https://discuss.ardupilot.org/t/rover-spins-in-auto-mode/83697) | skid | incident | ❌ normal | - | setup | 1132 sn |
| [Setting up throttle and steering on boat](https://discuss.ardupilot.org/t/setting-up-throttle-and-steering-on-boat/86641) | boat | incident | ❌ normal | - | motor | 1203 sn |
| [Mission commands are not executed](https://discuss.ardupilot.org/t/mission-commands-are-not-executed/90699) | boat | incident | ❌ normal | - | setup | 531 sn |
| [Guided Mode Object Avoidance Issue](https://discuss.ardupilot.org/t/guided-mode-object-avoidance-issue/91100) | ackermann | incident | ❌ normal | - | stuck | 477 sn |
| [Logical bug in avoidance: rover stops and user gets no control](https://github.com/ArduPilot/ardupilot/issues/18500) | ackermann | incident | ❌ normal | - | stuck | 99 sn |
| [Release Rover-4.4 as stable OK? #30](https://discuss.ardupilot.org/t/release-rover-4-4-as-stable-ok/106080/30) | ackermann | incident | ❌ normal | - | stuck | 345 sn |
| [What could be causing ardurover to lose track of next waypoint and res](https://discuss.ardupilot.org/t/what-could-be-causing-ardurover-to-lose-track-of-next-waypoint-and-reset-to-first-waypoint/131650) | skid | normal | ✅ incident | unknown | - | 1615 sn |
| [Rover-4.5.0-beta2 available for beta testing! #9](https://discuss.ardupilot.org/t/rover-4-5-0-beta2-available-for-beta-testing/113157/9) | skid | normal | ✅ incident | unknown | - | 75 sn |
| [EKF position estimation from DroneCAN ESC telemetry](https://discuss.ardupilot.org/t/ekf-position-estimation-from-dronecan-esc-telemetry/141553) | skid | normal | ✅ noflight | - | - | 37 sn |
| [RFND and DPTH log do not work with ArduRover 4.0](https://discuss.ardupilot.org/t/rfnd-and-dpth-log-do-not-work-with-ardurover-4-0/54672) | boat | normal | ✅ noflight | - | - | 121 sn |
| [Raspberry Pi Cannot Obtain GPS Information from Pixhawk 6C + DroneKit ](https://discuss.ardupilot.org/t/raspberry-pi-cannot-obtain-gps-information-from-pixhawk-6c-dronekit-ardurover-stable-4-2-3/91253) | omni | normal | ✅ noflight | - | - | 22 sn |
| [Help! About the DPTH message](https://discuss.ardupilot.org/t/help-about-the-dpth-message/96171) | boat | normal | ✅ noflight | - | - | 14 sn |
| [Raspberry Pi Cannot Obtain GPS Information from Pixhawk 6C + DroneKit ](https://github.com/ArduPilot/ardupilot/issues/21804) | omni | normal | ✅ noflight | - | - | 22 sn |
| [Oscillation in ekf estimates](https://discuss.ardupilot.org/t/oscillation-in-ekf-estimates/101507) | skid | normal | ✅ normal | - | - | 44 sn |
| [Boat takes a while to slow down in Acro mode](https://discuss.ardupilot.org/t/boat-takes-a-while-to-slow-down-in-acro-mode/110405) | boat | normal | ✅ normal | - | - | 1817 sn |
| [Delay time issue at a waypoint](https://discuss.ardupilot.org/t/delay-time-issue-at-a-waypoint/71410) | ackermann | normal | ✅ normal | - | - | 32 sn |
| [Project: Rough terrain navigation using Deep Reinforcement Learning Pa](https://discuss.ardupilot.org/t/project-rough-terrain-navigation-using-deep-reinforcement-learning-part-4-auto-navigation-fixed/79558) | ackermann | normal | ✅ normal | - | - | 6836 sn |
| [L1 Controller and dataflash logs](https://discuss.ardupilot.org/t/l1-controller-and-dataflash-logs/81565) | skid | normal | ✅ normal | - | - | 305 sn |
| [Rover "Tug" - Fine Tuning Steering Parameters](https://discuss.ardupilot.org/t/rover-tug-fine-tuning-steering-parameters/82466) | skid | normal | ✅ normal | - | - | 249 sn |
| [Rover-4.4.0-beta8 release #16](https://discuss.ardupilot.org/t/rover-4-4-0-beta8-release/107743/16) | ackermann | normal | ✅ normal | - | - | 1255 sn |
| [alinetimm/BIN-File-Viewer: 00000178.BIN](https://github.com/alinetimm/BIN-File-Viewer/blob/HEAD/00000178.BIN) | boat | unknown | ❌ incident | gps | - | 78 sn |
| [alinetimm/BIN-File-Viewer: 00000180.BIN](https://github.com/alinetimm/BIN-File-Viewer/blob/HEAD/00000180.BIN) | boat | unknown | ❌ incident | ekf | - | 161 sn |
| [alinetimm/BIN-File-Viewer: 00000179.BIN](https://github.com/alinetimm/BIN-File-Viewer/blob/HEAD/00000179.BIN) | boat | unknown | ❌ incident | ekf | - | 50 sn |
| [simoesusp/ArduRover: Experiment_Logs/2015-09-18 17-41-08.bin](https://github.com/simoesusp/ArduRover/blob/HEAD/Experiment_Logs/2015-09-18 17-41-08.bin) | ackermann | unknown | ✅ noflight | - | - | 146 sn |
| [simoesusp/ArduRover: Experiment_Logs/2015-09-18 17-22-51.bin](https://github.com/simoesusp/ArduRover/blob/HEAD/Experiment_Logs/2015-09-18 17-22-51.bin) | ackermann | unknown | ✅ noflight | - | - | 4811 sn |
| [peterbarker/dataflash-logs: 4.BIN](https://github.com/peterbarker/dataflash-logs/blob/HEAD/4.BIN) | ackermann | unknown | ✅ noflight | - | - | 1129 sn |
| [Poholos/dflog: testdata/rover.bin](https://github.com/Poholos/dflog/blob/HEAD/testdata/rover.bin) | ackermann | unknown | ✅ noflight | - | - | 20 sn |
| [alinetimm/BIN-File-Viewer: 00000181.BIN](https://github.com/alinetimm/BIN-File-Viewer/blob/HEAD/00000181.BIN) | boat | unknown | ✅ normal | - | - | 47 sn |
