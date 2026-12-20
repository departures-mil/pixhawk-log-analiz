param ([long]$Window, [string]$LogName, [string]$Fields, [switch]$ReplaceGraph)

$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName Accessibility
Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes, WindowsBase
Add-Type -ReferencedAssemblies Accessibility, UIAutomationClient, UIAutomationTypes, WindowsBase -TypeDefinition @'
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Text;
using System.Windows.Automation;
using Accessibility;

public static class PixhawkReviewPlot
{
    const int Tree = 0x1100;
    const int Next = Tree + 10;
    const int Select = Tree + 11;
    const int EnsureVisible = Tree + 20;
    const int ItemFromId = Tree + 42;
    const int IdFromItem = Tree + 43;
    const int Parent = 3;
    const int Caret = 9;
    const int Checked = 0x10;
    const int KeyDown = 0x100;
    const int KeyUp = 0x101;
    const int Space = 0x20;

    delegate bool WindowCallback(IntPtr hwnd, IntPtr parameter);
    [DllImport("user32.dll")] static extern bool EnumChildWindows(IntPtr hwnd, WindowCallback callback, IntPtr parameter);
    [DllImport("user32.dll", CharSet = CharSet.Unicode)] static extern int GetClassName(IntPtr hwnd, StringBuilder name, int length);
    [DllImport("user32.dll", CharSet = CharSet.Unicode)] static extern int GetWindowText(IntPtr hwnd, StringBuilder name, int length);
    [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr hwnd, out int pid);
    [DllImport("user32.dll")] static extern IntPtr SendMessageTimeout(IntPtr hwnd, uint msg, IntPtr wp, IntPtr lp, uint flags, uint timeout, out IntPtr result);
    [DllImport("oleacc.dll")] static extern int AccessibleObjectFromWindow(IntPtr hwnd, uint id, ref Guid iid, out IAccessible accessible);
    [DllImport("oleacc.dll")] static extern int AccessibleChildren(IAccessible accessible, int start, int count,
        [Out, MarshalAs(UnmanagedType.LPArray, ArraySubType = UnmanagedType.Struct)] object[] children, out int fetched);

    static IntPtr Send(IntPtr hwnd, int message, int wParam, IntPtr lParam)
    {
        return Send(hwnd, message, new IntPtr(wParam), lParam);
    }

    static IntPtr Send(IntPtr hwnd, int message, IntPtr wParam, IntPtr lParam)
    {
        IntPtr result;
        if (SendMessageTimeout(hwnd, (uint)message, wParam, lParam, 2, 2200, out result) == IntPtr.Zero)
            throw new InvalidOperationException("Mission Planner control is unavailable.");
        return result;
    }

    static void Verify(IntPtr window, string file)
    {
        int pid;
        if (GetWindowThreadProcessId(window, out pid) == 0 ||
            !String.Equals(Process.GetProcessById(pid).ProcessName, "MissionPlanner", StringComparison.OrdinalIgnoreCase))
            throw new InvalidOperationException("Review a Log window is unavailable.");
        var title = new StringBuilder(1024);
        GetWindowText(window, title, title.Capacity);
        string expected = "Log Browser - " + file;
        if (!String.Equals(title.ToString(), expected, StringComparison.OrdinalIgnoreCase) &&
            !title.ToString().StartsWith(expected + " - ", StringComparison.OrdinalIgnoreCase))
            throw new InvalidOperationException("Mission Planner has switched to another log.");
    }

    static string Key(IAccessible access, IntPtr tree, object child)
    {
        var segments = new List<string> { access.get_accName(child) };
        IntPtr item = Send(tree, ItemFromId, Convert.ToInt32(child), IntPtr.Zero);
        for (int depth = 0; depth < 5 && item != IntPtr.Zero; depth++)
        {
            item = Send(tree, Next, Parent, item);
            if (item != IntPtr.Zero)
                segments.Insert(0, access.get_accName(Send(tree, IdFromItem, item, IntPtr.Zero).ToInt32()));
        }
        return String.Join(".", segments);
    }

    public static string[] Plot(long handle, string file, string fields, bool replace)
    {
        IntPtr window = new IntPtr(handle);
        Verify(window, file);
        IntPtr tree = IntPtr.Zero;
        EnumChildWindows(window, (child, unused) =>
        {
            var type = new StringBuilder(256);
            GetClassName(child, type, type.Capacity);
            if (!type.ToString().Contains("SysTreeView32")) return true;
            tree = child;
            return false;
        }, IntPtr.Zero);
        if (tree == IntPtr.Zero) throw new InvalidOperationException("Review a Log message tree was not found.");
        if (replace)
        {
            var root = AutomationElement.FromHandle(window);
            var clear = root.FindFirst(TreeScope.Descendants, new PropertyCondition(AutomationElement.AutomationIdProperty, "BUT_cleargraph"))
                ?? root.FindFirst(TreeScope.Descendants, new PropertyCondition(AutomationElement.NameProperty, "Clear Graph"));
            if (clear == null) throw new InvalidOperationException("Review a Log Clear Graph control was not found.");
            Verify(window, file);
            ((InvokePattern)clear.GetCurrentPattern(InvokePattern.Pattern)).Invoke();
            // Give WinForms' asynchronous Invoke its turn before checking the new fields.
            Send(tree, 0, 0, IntPtr.Zero);
        }
        if (String.IsNullOrEmpty(fields)) return new string[0];
        IAccessible access;
        Guid iid = typeof(IAccessible).GUID;
        Marshal.ThrowExceptionForHR(AccessibleObjectFromWindow(tree, unchecked((uint)-4), ref iid, out access));
        object[] children = new object[access.accChildCount];
        int count;
        Marshal.ThrowExceptionForHR(AccessibleChildren(access, 0, children.Length, children, out count));
        var done = new List<string>();
        foreach (string field in fields.Split(';'))
        {
            int dot = field.IndexOf('.');
            if (dot <= 0) continue;
            string native = field.Replace("[", ".").Replace("]", "");
            string zero = field.Insert(dot, ".0");
            string leaf = field.Substring(dot + 1);
            object match = null;
            object primary = null;
            for (int i = 0; i < count; i++)
            {
                if (!(children[i] is int) || !String.Equals(access.get_accName(children[i]), leaf, StringComparison.OrdinalIgnoreCase))
                    continue;
                string key = Key(access, tree, children[i]);
                if (String.Equals(key, native, StringComparison.OrdinalIgnoreCase)) { match = children[i]; break; }
                if (String.Equals(key, zero, StringComparison.OrdinalIgnoreCase)) primary = children[i];
            }
            match = match ?? primary;
            if (match == null) continue;
            Verify(window, file);
            IntPtr item = Send(tree, ItemFromId, Convert.ToInt32(match), IntPtr.Zero);
            if (item == IntPtr.Zero) continue;
            Send(tree, EnsureVisible, 0, item);
            Send(tree, Select, Caret, item);
            if ((Convert.ToInt32(access.get_accState(match)) & Checked) == 0)
            {
                Send(tree, KeyDown, Space, new IntPtr(1));
                Send(tree, KeyUp, Space, new IntPtr(unchecked((int)0xc0000001)));
            }
            if ((Convert.ToInt32(access.get_accState(match)) & Checked) != 0)
                done.Add(field);
        }
        return done.ToArray();
    }
}
'@

[PixhawkReviewPlot]::Plot($Window, $LogName, $Fields, $ReplaceGraph.IsPresent)
