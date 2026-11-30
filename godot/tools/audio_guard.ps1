# Audio guard for browser checks: mutes, at Windows level, the audio sessions of Playwright test browsers
# (processes whose path contains ms-playwright) and reports if such a session was audible. The owner wears
# headphones - automated runs must never make a sound (2026-11-30: the test WebKit played the game music aloud;
# the in-page muting, MUTE_JS in web_smoke.py, turned out to be bypassable). ASCII only: Windows PowerShell 5
# reads a file without BOM as ANSI. See AGENTS.md / PORT_PLAN.md for the Russian description.
#   powershell -NoProfile -File godot/tools/audio_guard.ps1 -Seconds 0            - run until killed (web_smoke.py)
#   powershell -NoProfile -File godot/tools/audio_guard.ps1 -Seconds 30 -Report   - 30 s and a summary
param([int]$Seconds = 0, [string]$Match = 'ms-playwright', [switch]$Report, [int]$StepMs = 150)

Add-Type -TypeDefinition @'
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Runtime.InteropServices;

namespace WnbAudio {
    [ComImport, Guid("BCDE0395-E52F-467C-8E3D-C4579291692E")] class MMDeviceEnumerator { }

    [Guid("A95664D2-9614-4F35-A746-DE8DB63617E6"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
    interface IMMDeviceEnumerator {
        int EnumAudioEndpoints(int dataFlow, int stateMask, out IMMDeviceCollection devices);
        int GetDefaultAudioEndpoint(int dataFlow, int role, out IMMDevice device);
    }
    [Guid("0BD7A1BE-7A1A-44DB-8397-CC5392387B5E"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
    interface IMMDeviceCollection { int GetCount(out int n); int Item(int i, out IMMDevice device); }
    [Guid("D666063F-1587-4E43-81F1-B948E807363F"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
    interface IMMDevice { int Activate(ref Guid iid, int clsCtx, IntPtr p, [MarshalAs(UnmanagedType.IUnknown)] out object o); }
    [Guid("77AA99A0-1BD6-484F-8BC7-2C654C9A9B6F"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
    interface IAudioSessionManager2 {
        int GetAudioSessionControl(IntPtr g, int f, out IntPtr c);
        int GetSimpleAudioVolume(IntPtr g, int f, out IntPtr v);
        int GetSessionEnumerator(out IAudioSessionEnumerator e);
    }
    [Guid("E2F5BB11-0570-40CA-ACDD-3AA01277DEE8"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
    interface IAudioSessionEnumerator { int GetCount(out int n); int GetSession(int i, out IAudioSessionControl2 s); }
    [Guid("BFB7FF88-7239-4FC9-8FA2-07C950BE9C6D"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
    interface IAudioSessionControl2 {
        int GetState(out int state);
        int GetDisplayName(out IntPtr s); int SetDisplayName(IntPtr s, IntPtr g);
        int GetIconPath(out IntPtr s); int SetIconPath(IntPtr s, IntPtr g);
        int GetGroupingParam(out Guid g); int SetGroupingParam(ref Guid g, IntPtr c);
        int RegisterAudioSessionNotification(IntPtr n); int UnregisterAudioSessionNotification(IntPtr n);
        int GetSessionIdentifier(out IntPtr s); int GetSessionInstanceIdentifier(out IntPtr s);
        int GetProcessId(out uint pid);
    }
    [Guid("87CE5498-68D6-44E5-9215-6DA47EF883D8"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
    interface ISimpleAudioVolume {
        int SetMasterVolume(float v, ref Guid g); int GetMasterVolume(out float v);
        int SetMute([MarshalAs(UnmanagedType.Bool)] bool m, ref Guid g); int GetMute([MarshalAs(UnmanagedType.Bool)] out bool m);
    }
    [Guid("C02216F6-8C67-4B5B-9D00-D008E73E0064"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
    interface IAudioMeterInformation { int GetPeakValue(out float peak); }

    public class Hit { public int Pid; public string Name; public int State; public float Peak; public bool WasMuted; }

    public static class Guard {
        static Dictionary<int, string> paths = new Dictionary<int, string>();
        static string PathOf(int pid) {
            string p;
            if (paths.TryGetValue(pid, out p)) return p;
            try { p = Process.GetProcessById(pid).MainModule.FileName; } catch { p = ""; }
            paths[pid] = p; return p;
        }
        /// All audio sessions of processes whose path contains match: mute them, return what was found.
        public static List<Hit> Sweep(string match) {
            var hits = new List<Hit>();
            var en = (IMMDeviceEnumerator)new MMDeviceEnumerator();
            IMMDeviceCollection col; en.EnumAudioEndpoints(0, 1, out col);           // eRender, DEVICE_STATE_ACTIVE
            int nd; col.GetCount(out nd);
            Guid iid = typeof(IAudioSessionManager2).GUID, none = Guid.Empty;
            for (int d = 0; d < nd; d++) {
                IMMDevice dev; col.Item(d, out dev);
                object o; if (dev.Activate(ref iid, 23, IntPtr.Zero, out o) != 0) continue;
                IAudioSessionEnumerator se; ((IAudioSessionManager2)o).GetSessionEnumerator(out se);
                int ns; se.GetCount(out ns);
                for (int i = 0; i < ns; i++) {
                    IAudioSessionControl2 s; if (se.GetSession(i, out s) != 0) continue;
                    uint pid; s.GetProcessId(out pid);
                    if (pid == 0) continue;
                    string path = PathOf((int)pid);
                    if (path.IndexOf(match, StringComparison.OrdinalIgnoreCase) < 0) continue;
                    var h = new Hit(); h.Pid = (int)pid; h.Name = System.IO.Path.GetFileName(path);
                    s.GetState(out h.State);
                    try { ((IAudioMeterInformation)s).GetPeakValue(out h.Peak); } catch { }
                    var vol = (ISimpleAudioVolume)s;
                    vol.GetMute(out h.WasMuted);
                    if (!h.WasMuted) vol.SetMute(true, ref none);
                    hits.Add(h);
                }
            }
            return hits;
        }
    }
}
'@

$t0 = Get-Date
$seen = @{}
$unmuted = 0
$loud = 0.0
while ($true) {
    foreach ($h in [WnbAudio.Guard]::Sweep($Match)) {
        $key = "$($h.Pid)"
        if (-not $h.WasMuted) {
            $unmuted++
            "{0:HH:mm:ss.fff} MUTED: {1} pid {2}, session was not muted (state {3}, peak {4:0.0000})" -f (Get-Date), $h.Name, $h.Pid, $h.State, $h.Peak
        }
        if ($h.Peak -gt $loud) { $loud = $h.Peak }
        if (-not $seen.ContainsKey($key)) { $seen[$key] = $h.Name }
    }
    if ($Seconds -gt 0 -and ((Get-Date) - $t0).TotalSeconds -ge $Seconds) { break }
    Start-Sleep -Milliseconds $StepMs
}
if ($Report) {
    "AUDIO GUARD: test browser sessions {0} ({1}); muted on the fly {2}; highest signal peak in a session {3:0.0000}" -f $seen.Count, (($seen.Values | Sort-Object -Unique) -join ', '), $unmuted, $loud
}
