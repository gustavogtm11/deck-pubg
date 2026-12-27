import fs from 'node:fs';
import path from 'node:path';

const manifestPath = path.resolve('android/app/src/main/AndroidManifest.xml');
let manifest = fs.readFileSync(manifestPath, 'utf8');
if (!manifest.includes('usesCleartextTraffic')) {
  manifest = manifest.replace('<application', '<application android:usesCleartextTraffic="true" android:networkSecurityConfig="@xml/network_security_config"');
}
const permissions = [
  '<uses-permission android:name="android.permission.INTERNET" />',
  '<uses-permission android:name="android.permission.ACCESS_WIFI_STATE" />',
  '<uses-permission android:name="android.permission.CHANGE_WIFI_MULTICAST_STATE" />'
];
for (const permission of permissions) {
  if (!manifest.includes(permission)) {
    const manifestOpen = manifest.match(/<manifest\\b[^>]*>/s);
    if (!manifestOpen || manifestOpen.index === undefined) {
      throw new Error('Não foi possível localizar a abertura da tag <manifest> no AndroidManifest.xml');
    }
    const end = manifestOpen.index + manifestOpen[0].length;
    manifest = manifest.slice(0, end) + '\\n    ' + permission + manifest.slice(end);
  }
}
fs.writeFileSync(manifestPath, manifest);

const xmlDir = path.resolve('android/app/src/main/res/xml');
fs.mkdirSync(xmlDir, { recursive: true });
fs.writeFileSync(path.join(xmlDir, 'network_security_config.xml'),
  '<?xml version="1.0" encoding="utf-8"?>\\n' +
  '<network-security-config>\\n' +
  '  <base-config cleartextTrafficPermitted="true">\\n' +
  '    <trust-anchors><certificates src="system" /></trust-anchors>\\n' +
  '  </base-config>\\n' +
  '</network-security-config>\\n');

// Capacitor templates may place MainActivity in a package path different from appId,
// and may generate either Java or Kotlin. Register the plugin in the actual activity.
const javaRoot = path.resolve('android/app/src/main/java');
function findFile(dir, names) {
  if (!fs.existsSync(dir)) return null;
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) {
      const found = findFile(full, names);
      if (found) return found;
    } else if (names.includes(entry.name)) return full;
  }
  return null;
}
let activityPath = findFile(javaRoot, ['MainActivity.java', 'MainActivity.kt']);
let packageName = 'com.gustavogtm11.pubgdeck';
if (activityPath) {
  const activitySource = fs.readFileSync(activityPath, 'utf8');
  const packageMatch = activitySource.match(/^\\s*package\\s+([\\w.]+)/m);
  if (packageMatch) packageName = packageMatch[1];
}
const javaDir = path.join(javaRoot, ...packageName.split('.'));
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
  '            try (DatagramSocket socket = new DatagramSocket(8766)) {',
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
].join(String.fromCharCode(10));
fs.writeFileSync(path.join(javaDir, 'LanDiscoveryPlugin.java'), pluginSource);

if (!activityPath) {
  activityPath = path.join(javaDir, 'MainActivity.java');
  fs.writeFileSync(activityPath, [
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
  ].join(String.fromCharCode(10)));
} else {
  let activity = fs.readFileSync(activityPath, 'utf8');
  if (activityPath.endsWith('.kt')) {
    if (!activity.includes('LanDiscoveryPlugin::class.java')) {
      const packageLine = activity.match(/^package [^\\n]+\\n/m);
      if (packageLine && !activity.includes('import ' + packageName + '.LanDiscoveryPlugin')) {
        activity = activity.replace(packageLine[0], packageLine[0] + '\\nimport ' + packageName + '.LanDiscoveryPlugin\\n');
      }
      activity = activity.replace(/super\\.onCreate\\(savedInstanceState\\)/,
        'registerPlugin(LanDiscoveryPlugin::class.java)\\n        super.onCreate(savedInstanceState)');
    }
  } else {
    if (!activity.includes('LanDiscoveryPlugin.class')) {
      if (!activity.includes('import ' + packageName + '.LanDiscoveryPlugin') && !activity.includes('import LanDiscoveryPlugin;')) {
        activity = activity.replace(/(package [^;]+;)/, '$1\\n\\nimport ' + packageName + '.LanDiscoveryPlugin;');
      }
      activity = activity.replace('super.onCreate(savedInstanceState);',
        'registerPlugin(LanDiscoveryPlugin.class);\\n        super.onCreate(savedInstanceState);');
    }
  }
  fs.writeFileSync(activityPath, activity);
}

console.log('Registered LanDiscovery in ' + activityPath + ' and enabled local HTTP/UDP discovery.');
