// Narrow, optional installer for the unmodified official x64 Icaros package.
// Never run downloaded code here. Never set file associations from the elevated account.
using System;
using System.IO;
using System.IO.Compression;
using System.Security.Cryptography;
using System.Security.Principal;
using Microsoft.Win32;

[assembly: System.Reflection.AssemblyTitle("YT Downloader - Icaros MKV cover setup")]
[assembly: System.Reflection.AssemblyDescription("Install the optional Icaros thumbnail component")]

internal static class CoverSetup {
    // cover_setup._stage_archive converts the authenticated ZIP-LZMA to ZIP-STORE.
    // Only the exact known output (including every file name and byte) is allowed.
    const string Digest = "4a63da2122f6e73e290c73ef1bf73e795df4db1eb04677cfd496774fc5df85eb";
    const string Id = "{c5aec3ec-e812-4677-a9a7-4fee1f9aa000}";
    const string ClassKey = @"Software\Classes\CLSID\" + Id;
    const string Block = @"Software\Microsoft\Windows\CurrentVersion\Shell Extensions\Blocked";
    const string Provider = @"64-bit\IcarosThumbnailProvider.dll";

    static bool Blocked() {
        foreach (var hive in new[] {Registry.LocalMachine, Registry.CurrentUser})
            using (var key = hive.OpenSubKey(Block))
                if (key != null && key.GetValue(Id) != null) return true;
        return false;
    }

    static int Main(string[] args) {
        try {
            if (args.Length != 2 || (args[0] != "--install" && args[0] != "--verify")) return 2;
            bool verify = args[0] == "--verify";
            if (!verify && !new WindowsPrincipal(WindowsIdentity.GetCurrent()).IsInRole(WindowsBuiltInRole.Administrator))
                return 3;
            var path = Path.GetFullPath(args[1]);
            if (!Path.IsPathRooted(args[1]) || path.StartsWith(@"\\") ||
                new DriveInfo(Path.GetPathRoot(path)).DriveType != DriveType.Fixed) return 4;
            // Parse exactly the bytes we authenticated, with a strict size cap.
            var data = new byte[35200805];
            using (var stream = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.Read)) {
                if (stream.Length != data.Length) return 4;
                for (int n = 0; n < data.Length;) {
                    int read = stream.Read(data, n, data.Length - n);
                    if (read == 0) return 4;
                    n += read;
                }
            }
            using (var sha = SHA256.Create())
                if (BitConverter.ToString(sha.ComputeHash(data)).Replace("-", "").ToLowerInvariant() != Digest) return 4;
            using (var zip = new ZipArchive(new MemoryStream(data, false), ZipArchiveMode.Read)) {
                if (zip.GetEntry(Provider.Replace('\\', '/')) == null || zip.GetEntry("Licenses/Icaros License.txt") == null) return 4;
                if (verify) {
                    foreach (var entry in zip.Entries)
                        using (var input = entry.Open()) input.CopyTo(Stream.Null);
                    return 0;
                }
                return Install(zip);
            }
        } catch (Exception) { return 8; }
    }

    static int Install(ZipArchive zip) {
        if (Blocked()) return 5;
        // Never overwrite another installation or any user's existing server.
        using (var old = Registry.LocalMachine.OpenSubKey(ClassKey))
            if (old != null) return 6;
        string root = Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles);
        if (!Environment.Is64BitProcess || String.IsNullOrEmpty(root)) return 8;
        string dest = Path.Combine(root, "YTDownloader Icaros 3.3.6");
        if (Directory.Exists(dest) || File.Exists(dest)) return 6;
        var temp = Path.Combine(root, "YTDownloader-Icaros-" + Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(temp);
        bool moved = false, created = false, success = false;
        try {
            foreach (var entry in zip.Entries) {
                string file = Path.GetFullPath(Path.Combine(temp, entry.FullName));
                if (!file.StartsWith(temp + @"\", StringComparison.OrdinalIgnoreCase)) return 4;
                if (String.IsNullOrEmpty(entry.Name)) { Directory.CreateDirectory(file); continue; }
                Directory.CreateDirectory(Path.GetDirectoryName(file));
                using (var input = entry.Open())
                using (var output = new FileStream(file, FileMode.CreateNew, FileAccess.Write))
                    input.CopyTo(output);
            }
            if (Blocked()) return 5;
            Directory.Move(temp, dest);
            moved = true;
            using (var old = Registry.LocalMachine.OpenSubKey(ClassKey))
                if (old != null) return 6;
            using (var cls = Registry.LocalMachine.CreateSubKey(ClassKey)) {
                created = true;
                cls.SetValue("", "Icaros Thumbnail Provider");
                using (var server = cls.CreateSubKey("InprocServer32")) {
                    server.SetValue("", Path.Combine(dest, Provider));
                    server.SetValue("ThreadingModel", "Apartment");
                }
            }
            success = true;
            return 0;
        } finally {
            if (!success) {
                if (created) Registry.LocalMachine.DeleteSubKeyTree(ClassKey, false);
                Directory.Delete(moved ? dest : temp, true);
            }
        }
    }
}
