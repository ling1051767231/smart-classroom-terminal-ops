using System;
using System.IO;
using System.Net;
using System.Text;
using Microsoft.Win32;
using System.Collections.Generic;
using System.Diagnostics;
using System.Runtime.InteropServices;

class Scout {
    [DllImport("advapi32.dll", CharSet = CharSet.Unicode)]
    static extern int RegOpenKeyEx(IntPtr hKey, string subKey, int options, int samDesired, out IntPtr phkResult);

    [DllImport("advapi32.dll")]
    static extern int RegQueryInfoKey(IntPtr hKey, StringBuilder className, ref int classLen,
        IntPtr reserved, out int subKeys, out int maxSubKeyLen, out int maxClassLen,
        out int values, out int maxValueNameLen, out int maxValueLen,
        out int securityDescriptor, out long lastWriteTime);

    [DllImport("advapi32.dll")]
    static extern int RegCloseKey(IntPtr hKey);

    static readonly IntPtr HKEY_LOCAL_MACHINE = new IntPtr(unchecked((int)0x80000002));
    static readonly IntPtr HKEY_CURRENT_USER = new IntPtr(unchecked((int)0x80000001));
    static readonly IntPtr HKEY_USERS = new IntPtr(unchecked((int)0x80000003));

    static string GetKeyLastWriteTime(IntPtr hive, string relativePath) {
        IntPtr handle;
        if (RegOpenKeyEx(hive, relativePath, 0, 0x20019, out handle) != 0) return "";

        try {
            StringBuilder sb = new StringBuilder(255);
            int classLen = 255;
            int subKeys, maxSubKeyLen, maxClassLen, values, maxValueNameLen, maxValueLen, securityDescriptor;
            long lastWriteTime;

            if (RegQueryInfoKey(handle, sb, ref classLen, IntPtr.Zero,
                out subKeys, out maxSubKeyLen, out maxClassLen,
                out values, out maxValueNameLen, out maxValueLen,
                out securityDescriptor, out lastWriteTime) == 0) {
                return DateTime.FromFileTime(lastWriteTime).ToString("yyyy-MM-dd");
            }

            return "";
        } finally {
            RegCloseKey(handle);
        }
    }

    static string JsonEscape(string s) {
        if (s == null) return "";
        return s.Replace("\\", "\\\\").Replace("\"", "\\\"").Replace("\r", "").Replace("\n", "");
    }

    static string GetArgValue(string[] args, string prefix) {
        foreach (string arg in args) {
            if (arg.StartsWith(prefix, StringComparison.OrdinalIgnoreCase)) {
                return arg.Substring(prefix.Length);
            }
        }
        return "";
    }

    static string CleanOneLine(string s) {
        if (string.IsNullOrEmpty(s)) return "";
        return s.Replace("\r", " ").Replace("\n", " ").Trim();
    }

    static string QuoteArg(string s) {
        if (s == null) return "";
        if (s.IndexOf(' ') < 0 && s.IndexOf('"') < 0) return s;
        return "\"" + s.Replace("\"", "\\\"") + "\"";
    }

    static string[] GetShadowDefenderStatus(string sdPassword) {
        string cmdTool = @"C:\Program Files\Shadow Defender\CmdTool.exe";
        if (!File.Exists(cmdTool)) {
            return new string[] { "未知/检查失败", "未找到 CmdTool.exe" };
        }

        try {
            ProcessStartInfo psi = new ProcessStartInfo();
            psi.FileName = cmdTool;
            psi.Arguments = string.IsNullOrEmpty(sdPassword) ? "/list" : "/pwd:" + QuoteArg(sdPassword) + " /list";
            psi.UseShellExecute = false;
            psi.CreateNoWindow = true;
            psi.RedirectStandardOutput = true;
            psi.RedirectStandardError = true;

            using (Process p = Process.Start(psi)) {
                if (!p.WaitForExit(10000)) {
                    try { p.Kill(); } catch {}
                    return new string[] { "未知/检查失败", "CmdTool 执行超时" };
                }

                string output = p.StandardOutput.ReadToEnd();
                string error = p.StandardError.ReadToEnd();
                string detail = CleanOneLine(output + " " + error);
                string lower = detail.ToLowerInvariant();

                if (lower.Contains("c: is not in shadow mode")) {
                    return new string[] { "未保护", detail };
                }
                if (lower.Contains("c: is in shadow mode")) {
                    return new string[] { "保护中", detail };
                }
                if (p.ExitCode != 0) {
                    return new string[] { "未知/检查失败", string.IsNullOrEmpty(detail) ? ("CmdTool ExitCode=" + p.ExitCode) : detail };
                }

                return new string[] { "未知/检查失败", string.IsNullOrEmpty(detail) ? "CmdTool 未返回可识别状态" : detail };
            }
        } catch (Exception ex) {
            return new string[] { "未知/检查失败", ex.Message };
        }
    }

    static void Main(string[] args) {
        string serverIp = "YOUR_SERVER_IP";
        string txtUrl = "http://" + serverIp + ":8080/03-Scripts/学校软件版本基准配置.txt";
        string postUrl = "http://" + serverIp + ":8081";

        try {
            WebClient client = new WebClient();
            client.Encoding = Encoding.UTF8;

            string configData = client.DownloadString(txtUrl);
            List<string> softwareNames = new List<string>();

            using (StringReader reader = new StringReader(configData)) {
                string line;
                while ((line = reader.ReadLine()) != null) {
                    string trimmed = line.Trim();
                    if (string.IsNullOrEmpty(trimmed) || trimmed.StartsWith("#")) continue;
                    if (trimmed.Contains("=")) {
                        softwareNames.Add(trimmed.Split('=')[0].Trim());
                    }
                }
            }

            Dictionary<string, string> installedApps = new Dictionary<string, string>();

            string[] hklmPaths = {
                @"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall",
                @"SOFTWARE\Wow6432Node\Microsoft\Windows\CurrentVersion\Uninstall"
            };

            foreach (string path in hklmPaths) {
                using (RegistryKey key = Registry.LocalMachine.OpenSubKey(path)) {
                    ScanKey(key, softwareNames, installedApps);
                }
            }

            using (RegistryKey key = Registry.CurrentUser.OpenSubKey(@"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall")) {
                ScanKey(key, softwareNames, installedApps);
            }

            using (RegistryKey users = Registry.Users) {
                foreach (string sid in users.GetSubKeyNames()) {
                    if (sid.EndsWith("_Classes", StringComparison.OrdinalIgnoreCase)) continue;
                    if (sid.StartsWith("S-1-5-18", StringComparison.OrdinalIgnoreCase)) continue;
                    if (sid.StartsWith("S-1-5-19", StringComparison.OrdinalIgnoreCase)) continue;
                    if (sid.StartsWith("S-1-5-20", StringComparison.OrdinalIgnoreCase)) continue;

                    try {
                        using (RegistryKey key = Registry.Users.OpenSubKey(
                            sid + @"\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall")) {
                            ScanKey(key, softwareNames, installedApps);
                        }
                    } catch {
                    }
                }
            }

            string sdPassword = GetArgValue(args, "/sdpwd:");
            string[] shadowDefender = GetShadowDefenderStatus(sdPassword);

            StringBuilder json = new StringBuilder();
            json.Append("{");
            json.AppendFormat("\"ComputerName\":\"{0}\",", JsonEscape(Environment.MachineName));
            json.Append("\"Software\":{");

            List<string> entries = new List<string>();
            foreach (string target in softwareNames) {
                string ver = installedApps.ContainsKey(target) ? installedApps[target] : "未找到安装记录";
                entries.Add(string.Format("\"{0}\":\"{1}\"", JsonEscape(target), JsonEscape(ver)));
            }

            json.Append(string.Join(",", entries.ToArray()));
            json.Append("},");
            json.AppendFormat("\"ShadowDefenderStatus\":\"{0}\",", JsonEscape(shadowDefender[0]));
            json.AppendFormat("\"ShadowDefenderDetail\":\"{0}\"", JsonEscape(shadowDefender[1]));
            json.Append("}");

            client.Headers[HttpRequestHeader.ContentType] = "application/json; charset=utf-8";
            client.UploadData(postUrl, "POST", Encoding.UTF8.GetBytes(json.ToString()));
        } catch (Exception ex) {
            try {
                string logDir = @"Z:\04-Docs\ScoutLogs";
                if (!Directory.Exists(logDir)) Directory.CreateDirectory(logDir);

                string logFile = Path.Combine(logDir,
                    string.Format("scout_error_{0}_{1:yyyyMMdd_HHmmss}.txt", Environment.MachineName, DateTime.Now));

                string logContent = string.Format(
                    "[{0:yyyy-MM-dd HH:mm:ss}] Scout 运行错误\r\n电脑名称: {1}\r\n错误信息: {2}\r\n详细堆栈: {3}\r\n",
                    DateTime.Now, Environment.MachineName, ex.Message, ex.ToString());

                File.WriteAllText(logFile, logContent);
            } catch {
            }
        }
    }

    static void ScanKey(RegistryKey key, List<string> softwareNames, Dictionary<string, string> installedApps) {
        if (key == null) return;

        foreach (string subkeyName in key.GetSubKeyNames()) {
            using (RegistryKey subkey = key.OpenSubKey(subkeyName)) {
                if (subkey == null) continue;

                object systemComponent = subkey.GetValue("SystemComponent");
                if (systemComponent != null && systemComponent.ToString() == "1") continue;

                object parentKeyName = subkey.GetValue("ParentKeyName");
                if (parentKeyName != null && !string.IsNullOrEmpty(parentKeyName.ToString())) continue;

                object displayName = subkey.GetValue("DisplayName");
                object displayVersion = subkey.GetValue("DisplayVersion");
                object installDate = subkey.GetValue("InstallDate");

                if (displayName == null) continue;

                string appName = displayName.ToString().Trim();
                string appVer = displayVersion != null ? displayVersion.ToString().Trim() : "未知版本";
                string appDate = "";

                if (installDate != null) {
                    string rawDate = installDate.ToString().Trim();
                    if (rawDate.Length == 8) {
                        appDate = rawDate.Substring(0, 4) + "-" + rawDate.Substring(4, 2) + "-" + rawDate.Substring(6, 2);
                    } else {
                        appDate = rawDate;
                    }
                } else {
                    string fullKeyPath = subkey.Name;

                    if (fullKeyPath.StartsWith("HKEY_LOCAL_MACHINE\\")) {
                        appDate = GetKeyLastWriteTime(HKEY_LOCAL_MACHINE,
                            fullKeyPath.Substring("HKEY_LOCAL_MACHINE\\".Length));
                    } else if (fullKeyPath.StartsWith("HKEY_CURRENT_USER\\")) {
                        appDate = GetKeyLastWriteTime(HKEY_CURRENT_USER,
                            fullKeyPath.Substring("HKEY_CURRENT_USER\\".Length));
                    } else if (fullKeyPath.StartsWith("HKEY_USERS\\")) {
                        appDate = GetKeyLastWriteTime(HKEY_USERS,
                            fullKeyPath.Substring("HKEY_USERS\\".Length));
                    }
                }

                foreach (string target in softwareNames) {
                    bool isMatch = false;

                    if (target.Equals("微信", StringComparison.OrdinalIgnoreCase)) {
                        if (appName == "微信") isMatch = true;
                    } else if (target.Equals("雨课堂", StringComparison.OrdinalIgnoreCase)) {
                        if (appName == "雨课堂") isMatch = true;
                    } else if (target.Equals("哔哩哔哩", StringComparison.OrdinalIgnoreCase)) {
                        if (appName == "哔哩哔哩") isMatch = true;
                    } else if (target.Equals("WPS Office", StringComparison.OrdinalIgnoreCase)) {
                        if (appName.StartsWith("WPS Office", StringComparison.OrdinalIgnoreCase)) isMatch = true;
                    } else {
                        if (appName.IndexOf(target, StringComparison.OrdinalIgnoreCase) >= 0) isMatch = true;
                    }

                    if (isMatch) {
                        installedApps[target] = appVer + "|" + appDate;
                    }
                }
            }
        }
    }
}
