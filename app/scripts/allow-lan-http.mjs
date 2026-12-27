import fs from 'node:fs';
import path from 'node:path';

const manifestPath = path.resolve('android/app/src/main/AndroidManifest.xml');
const manifest = fs.readFileSync(manifestPath, 'utf8');
const patched = manifest.replace(
  /<application\b/,
  '<application android:usesCleartextTraffic="true" android:networkSecurityConfig="@xml/network_security_config"'
);
if (patched === manifest && !manifest.includes('usesCleartextTraffic')) {
  throw new Error('Could not patch Android application manifest for local HTTP connection.');
}
fs.writeFileSync(manifestPath, patched);
const xmlDir = path.resolve('android/app/src/main/res/xml');
fs.mkdirSync(xmlDir, { recursive: true });
fs.writeFileSync(path.join(xmlDir, 'network_security_config.xml'),
  '<?xml version="1.0" encoding="utf-8"?>\n' +
  '<network-security-config>\n' +
  '  <base-config cleartextTrafficPermitted="true">\n' +
  '    <trust-anchors><certificates src="system" /></trust-anchors>\n' +
  '  </base-config>\n' +
  '</network-security-config>\n');
console.log('Enabled HTTP access for the user-configured local Windows agent.');


const appDir = path.resolve('android/app/src/main');
const packageName = 'com.gustavogtm11.pubgdeck';
const javaDir = path.join(appDir, 'java', ...packageName.split('.'));
fs.mkdirSync(javaDir, { recursive: true });
const pluginSource = [
  'package ' + packageName + ';',
  '',
  'import com.getcapacitor.JSObject;',
  'import com.getcapacitor.Plugin;',
  'import com.getcapacitor.PluginCall;',
  'import com.getcapacitor.PluginMethod;',
  'import com.getcapacitor.annotation.CapacitorPlugin;',
  'import java.net.DatagramPacket;',
  'import java.net.DatagramSocket;',
  'import java.net.SocketTimeoutException;',
  'import org.json.JSONObject;',
  '',
  '@CapacitorPlugin(name = "LanDiscovery")',
  'public class LanDiscoveryPlugin extends Plugin {',
  '    @PluginMethod',
  '    public void discover(PluginCall call) {',
  '        new Thread(() -> {',
  '            try (DatagramSocket socket = new DatagramSocket(0)) {',
  '                socket.setBroadcast(true);',
  '                socket.setSoTimeout(9000);',
  '                byte[] buffer = new byte[2048];',
  '                long deadline = System.currentTimeMillis() + 9000;',
  '                while (System.currentTimeMillis() < deadline) {',
  '                    DatagramPacket packet = new DatagramPacket(buffer, buffer.length);',
  '                    socket.receive(packet);',
  '                    JSONObject data = new JSONObject(new String(packet.getData(), packet.getOffset(), packet.getLength(), "UTF-8"));',
  '                    if (!"pubg-deck-discovery".equals(data.optString("service"))) continue;',
  '                    JSObject result = new JSObject();',
  '                    result.put("ip", data.optString("ip", packet.getAddress().getHostAddress()));',
  '                    result.put("host", data.optString("host", "Computador"));',
  '                    result.put("port", data.optInt("port", 8765));',
  '                    call.resolve(result);',
  '                    return;',
  '                }',
  '                call.reject("Nenhum computador PUBG Deck encontrado na rede local.");',
  '            } catch (SocketTimeoutException timeout) {',
  '                call.reject("Nenhum computador PUBG Deck encontrado na rede local.");',
  '            } catch (Exception error) {',
  '                call.reject("Falha ao procurar o computador: " + error.getMessage());',
  '            }',
  '        }).start();',
  '    }',
  '}'
].join('\\n');
fs.writeFileSync(path.join(javaDir, 'LanDiscoveryPlugin.java'), pluginSource);
const mainActivity = path.join(javaDir, 'MainActivity.java');
if (fs.existsSync(mainActivity)) {
  let activity = fs.readFileSync(mainActivity, 'utf8');
  if (!activity.includes('LanDiscoveryPlugin.class')) {
    activity = activity.replace(/super\\.onCreate\\(savedInstanceState\\);/, 'registerPlugin(LanDiscoveryPlugin.class);\\n        super.onCreate(savedInstanceState);');
    fs.writeFileSync(mainActivity, activity);
  }
} else {
  fs.writeFileSync(mainActivity, \`package \${packageName};

import android.os.Bundle;
import com.getcapacitor.BridgeActivity;

public class MainActivity extends BridgeActivity {
    @Override
    public void onCreate(Bundle savedInstanceState) {
        registerPlugin(LanDiscoveryPlugin.class);
        super.onCreate(savedInstanceState);
    }
}
\`);
}
let securedManifest = fs.readFileSync(manifestPath, 'utf8');
for (const permission of [
  '<uses-permission android:name="android.permission.INTERNET" />',
  '<uses-permission android:name="android.permission.ACCESS_WIFI_STATE" />',
  '<uses-permission android:name="android.permission.CHANGE_WIFI_MULTICAST_STATE" />'
]) {
  if (!securedManifest.includes(permission)) securedManifest = securedManifest.replace(/<manifest\\b[^>]*>/, match => match + '\\n    ' + permission);
}
fs.writeFileSync(manifestPath, securedManifest);
console.log('Installed PUBG Deck LAN discovery plugin and Android network permissions.');} else {
  const mainActivitySource = [
    'package ' + packageName + ';',
    '',
    'import android.os.Bundle;',
    'import com.getcapacitor.BridgeActivity;',
    '',
    'public class MainActivity extends BridgeActivity {',
    '    @Override',
    '    public void onCreate(Bundle savedInstanceState) {',
    '        registerPlugin(LanDiscoveryPlugin.class);',
    '        super.onCreate(savedInstanceState);',
    '    }',
    '}'
  ].join('\\n');
  fs.writeFileSync(mainActivity, mainActivitySource);
}mport fs from 'node:fs';
import path from 'node:path';

const manifestPath = path.resolve('android/app/src/main/AndroidManifest.xml');
const manifest = fs.readFileSync(manifestPath, 'utf8');
const patched = manifest.replace(
  /<application\b/,
  '<application android:usesCleartextTraffic="true" android:networkSecurityConfig="@xml/network_security_config"'
);
if (patched === manifest && !manifest.includes('usesCleartextTraffic')) {
  throw new Error('Could not patch Android application manifest for local HTTP connection.');
}
fs.writeFileSync(manifestPath, patched);
const xmlDir = path.resolve('android/app/src/main/res/xml');
fs.mkdirSync(xmlDir, { recursive: true });
fs.writeFileSync(path.join(xmlDir, 'network_security_config.xml'),
  '<?xml version="1.0" encoding="utf-8"?>\n' +
  '<network-security-config>\n' +
  '  <base-config cleartextTrafficPermitted="true">\n' +
  '    <trust-anchors><certificates src="system" /></trust-anchors>\n' +
  '  </base-config>\n' +
  '</network-security-config>\n');
console.log('Enabled HTTP access for the user-configured local Windows agent.');


const appDir = path.resolve('android/app/src/main');
const packageName = 'com.gustavogtm11.pubgdeck';
const javaDir = path.join(appDir, 'java', ...packageName.split('.'));
fs.mkdirSync(javaDir, { recursive: true });
const pluginSource = [
  'package ' + packageName + ';',
  '',
  'import com.getcapacitor.JSObject;',
  'import com.getcapacitor.Plugin;',
  'import com.getcapacitor.PluginCall;',
  'import com.getcapacitor.PluginMethod;',
  'import com.getcapacitor.annotation.CapacitorPlugin;',
  'import java.net.DatagramPacket;',
  'import java.net.DatagramSocket;',
  'import java.net.SocketTimeoutException;',
  'import org.json.JSONObject;',
  '',
  '@CapacitorPlugin(name = "LanDiscovery")',
  'public class LanDiscoveryPlugin extends Plugin {',
  '    @PluginMethod',
  '    public void discover(PluginCall call) {',
  '        new Thread(() -> {',
  '            try (DatagramSocket socket = new DatagramSocket(0)) {',
  '                socket.setBroadcast(true);',
  '                socket.setSoTimeout(9000);',
  '                byte[] buffer = new byte[2048];',
  '                long deadline = System.currentTimeMillis() + 9000;',
  '                while (System.currentTimeMillis() < deadline) {',
  '                    DatagramPacket packet = new DatagramPacket(buffer, buffer.length);',
  '                    socket.receive(packet);',
  '                    JSONObject data = new JSONObject(new String(packet.getData(), packet.getOffset(), packet.getLength(), "UTF-8"));',
  '                    if (!"pubg-deck-discovery".equals(data.optString("service"))) continue;',
  '                    JSObject result = new JSObject();',
  '                    result.put("ip", data.optString("ip", packet.getAddress().getHostAddress()));',
  '                    result.put("host", data.optString("host", "Computador"));',
  '                    result.put("port", data.optInt("port", 8765));',
  '                    call.resolve(result);',
  '                    return;',
  '                }',
  '                call.reject("Nenhum computador PUBG Deck encontrado na rede local.");',
  '            } catch (SocketTimeoutException timeout) {',
  '                call.reject("Nenhum computador PUBG Deck encontrado na rede local.");',
  '            } catch (Exception error) {',
  '                call.reject("Falha ao procurar o computador: " + error.getMessage());',
  '            }',
  '        }).start();',
  '    }',
  '}'
].join('\\n');
fs.writeFileSync(path.join(javaDir, 'LanDiscoveryPlugin.java'), pluginSource);
const mainActivity = path.join(javaDir, 'MainActivity.java');
if (fs.existsSync(mainActivity)) {
  let activity = fs.readFileSync(mainActivity, 'utf8');
  if (!activity.includes('LanDiscoveryPlugin.class')) {
    activity = activity.replace(/super\\.onCreate\\(savedInstanceState\\);/, 'registerPlugin(LanDiscoveryPlugin.class);\\n        super.onCreate(savedInstanceState);');
    fs.writeFileSync(mainActivity, activity);
  }
} else {
  fs.writeFileSync(mainActivity, \`package \${packageName};

import android.os.Bundle;
import com.getcapacitor.BridgeActivity;

public class MainActivity extends BridgeActivity {
    @Override
    public void onCreate(Bundle savedInstanceState) {
        registerPlugin(LanDiscoveryPlugin.class);
        super.onCreate(savedInstanceState);
    }
}
\`);
}
let securedManifest = fs.readFileSync(manifestPath, 'utf8');
for (const permission of [
  '<uses-permission android:name="android.permission.INTERNET" />',
  '<uses-permission android:name="android.permission.ACCESS_WIFI_STATE" />',
  '<uses-permission android:name="android.permission.CHANGE_WIFI_MULTICAST_STATE" />'
]) {
  if (!securedManifest.includes(permission)) securedManifest = securedManifest.replace(/<manifest\\b[^>]*>/, match => match + '\\n    ' + permission);
}
fs.writeFileSync(manifestPath, securedManifest);
console.log('Installed PUBG Deck LAN discovery plugin and Android network permissions.');
