using System;
using System.IO;
using System.Net;
using System.Text;
using Microsoft.Win32;
using System.Collections.Generic;
using System.Runtime.InteropServices;

class Scout {

    // 🌟 P/Invoke：获取注册表项的最后写入时间（用作备用安装日期）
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

    static string GetKeyLastWriteTime(IntPtr hive, string relativePath) {
        IntPtr handle;
        if (RegOpenKeyEx(hive, relativePath, 0, 0x20019, out handle) != 0)
            return "";
        try {
            StringBuilder sb = new StringBuilder(255);
            int classLen = 255;
            int subKeys, maxSubKeyLen, maxClassLen, values, maxValueNameLen, maxValueLen, securityDescriptor;
            long lastWriteTime;
            if (RegQueryInfoKey(handle, sb, ref classLen, IntPtr.Zero,
                out subKeys, out maxSubKeyLen, out maxClassLen,
                out values, out maxValueNameLen, out maxValueLen,
                out securityDescriptor, out lastWriteTime) == 0) {
                DateTime dt = DateTime.FromFileTime(lastWriteTime);
                return dt.ToString("yyyy-MM-dd");
            }
            return "";
        } finally {
            RegCloseKey(handle);
        }
    }

    static void Main() {
        string serverIp = Environment.GetEnvironmentVariable("OPS_SERVER_IP") ?? "YOUR_SERVER_IP";
        string txtUrl = "http://" + serverIp + ":8080/03-Scripts/software_baseline.txt";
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

            // 1. 扫描 HKLM (本地机器 32位和64位)
            string[] hklmPaths = {
                @"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall",
                @"SOFTWARE\Wow6432Node\Microsoft\Windows\CurrentVersion\Uninstall"
            };
            foreach (string path in hklmPaths) {
                using (RegistryKey key = Registry.LocalMachine.OpenSubKey(path)) {
                    ScanKey(key, softwareNames, installedApps);
                }
            }

            // 2. 扫描 HKCU (当前用户 - 兼容WPS校园版)
            using (RegistryKey key = Registry.CurrentUser.OpenSubKey(@"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall")) {
                ScanKey(key, softwareNames, installedApps);
            }

            // 3. 组建 JSON
            StringBuilder json = new StringBuilder();
            json.Append("{");
            json.AppendFormat("\"ComputerName\":\"{0}\",", Environment.MachineName);
            json.Append("\"Software\":{");
            List<string> entries = new List<string>();
            foreach (string target in softwareNames) {
                string ver = installedApps.ContainsKey(target) ? installedApps[target] : "未找到安装记录";
                entries.Add(string.Format("\"{0}\":\"{1}\"", target, ver));
            }
            json.Append(string.Join(",", entries.ToArray()));
            json.Append("}}");

            // 4. 发送
            client.Headers[HttpRequestHeader.ContentType] = "application/json; charset=utf-8";
            client.UploadData(postUrl, "POST", Encoding.UTF8.GetBytes(json.ToString()));
        } catch (Exception ex) {
            try {
                string logDir = Environment.GetEnvironmentVariable("OPS_SCOUT_LOG_DIR") ?? @"C:\ProgramData\SmartClassroomOps\ScoutLogs";
                if (!Directory.Exists(logDir)) {
                    Directory.CreateDirectory(logDir);
                }
                string logFile = Path.Combine(logDir,
                    string.Format("scout_error_{0}_{1:yyyyMMdd_HHmmss}.txt",
                        Environment.MachineName, DateTime.Now));
                string logContent = string.Format(
                    "[{0:yyyy-MM-dd HH:mm:ss}] Scout 运行错误\r\n" +
                    "电脑名称: {1}\r\n" +
                    "错误信息: {2}\r\n" +
                    "详细堆栈: {3}\r\n",
                    DateTime.Now, Environment.MachineName, ex.Message, ex.ToString());
                File.WriteAllText(logFile, logContent);
            } catch {
                // 写日志也失败了，彻底静默
            }
        }
    }

    static void ScanKey(RegistryKey key, List<string> softwareNames, Dictionary<string, string> installedApps) {
        if (key == null) return;
        foreach (string subkeyName in key.GetSubKeyNames()) {
            using (RegistryKey subkey = key.OpenSubKey(subkeyName)) {
                if (subkey != null) {
                    // 🌟 核心：100% 模拟 Windows“应用和功能”，排除系统组件和升级补丁
                    object systemComponent = subkey.GetValue("SystemComponent");
                    if (systemComponent != null && systemComponent.ToString() == "1") continue;

                    object parentKeyName = subkey.GetValue("ParentKeyName");
                    if (parentKeyName != null && !string.IsNullOrEmpty(parentKeyName.ToString())) continue;

                    object displayName = subkey.GetValue("DisplayName");
                    object displayVersion = subkey.GetValue("DisplayVersion");
                    object installDate = subkey.GetValue("InstallDate");
                    if (displayName != null) {
                        string appName = displayName.ToString().Trim();
                        string appVer = displayVersion != null ? displayVersion.ToString().Trim() : "未知版本";
                        string appDate = "";
                        if (installDate != null) {
                            string rawDate = installDate.ToString().Trim();
                            if (rawDate.Length == 8) {
                                appDate = rawDate.Substring(0,4) + "-" + rawDate.Substring(4,2) + "-" + rawDate.Substring(6,2);
                            } else {
                                appDate = rawDate;
                            }
                        } else {
                            // 🌟 备用：注册表没有 InstallDate 时，用注册表项的最后写入时间作为近似安装日期
                            string fullKeyPath = subkey.Name;
                            // subkey.Name 格式如 "HKEY_LOCAL_MACHINE\SOFTWARE\Microsoft\..."
                            if (fullKeyPath.StartsWith("HKEY_LOCAL_MACHINE\\")) {
                                appDate = GetKeyLastWriteTime(HKEY_LOCAL_MACHINE,
                                    fullKeyPath.Substring("HKEY_LOCAL_MACHINE\\".Length));
                            } else if (fullKeyPath.StartsWith("HKEY_CURRENT_USER\\")) {
                                appDate = GetKeyLastWriteTime(HKEY_CURRENT_USER,
                                    fullKeyPath.Substring("HKEY_CURRENT_USER\\".Length));
                            }
                        }
                        
                        foreach (string target in softwareNames) {
                            bool isMatch = false;
                            
                            // 🌟 核心改进：严格名称校验，绝不误判
                            if (target.Equals("示例聊天软件", StringComparison.OrdinalIgnoreCase)) {
                                if (appName == "示例聊天软件") isMatch = true;
                            }
                            else if (target.Equals("示例教学插件", StringComparison.OrdinalIgnoreCase)) {
                                if (appName == "示例教学插件") isMatch = true;
                            }
                            else if (target.Equals("示例媒体软件", StringComparison.OrdinalIgnoreCase)) {
                                if (appName == "示例媒体软件") isMatch = true;
                            }
                            else if (target.Equals("WPS Office", StringComparison.OrdinalIgnoreCase)) {
                                // WPS 主程序必定以 WPS Office 开头，完美避开“计算机二级WPS”等题库程序！
                                if (appName.StartsWith("WPS Office", StringComparison.OrdinalIgnoreCase)) isMatch = true;
                            }
                            else {
                                // 备用：其他自定义软件默认使用模糊包含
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
    }
}
