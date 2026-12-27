import fs from 'node:fs';
import path from 'node:path';

const manifestPath = path.resolve('android/app/src/main/AndroidManifest.xml');
let manifest = fs.readFileSync(manifestPath, 'utf8');

const manifestStart = manifest.indexOf('<manifest');
if (manifestStart < 0) throw new Error('Tag <manifest> não encontrada no AndroidManifest.xml.');
const manifestEnd = manifest.indexOf('>', manifestStart);
if (manifestEnd < 0) throw new Error('Tag <manifest> incompleta no AndroidManifest.xml.');

const permissions = [
  'android.permission.INTERNET',
  'android.permission.ACCESS_WIFI_STATE',
  'android.permission.CHANGE_WIFI_MULTICAST_STATE'
];
let insertion = '';
for (const permission of permissions) {
  const tag = '<uses-permission android:name="' + permission + '" />';
  if (!manifest.includes('android:name="' + permission + '"')) insertion += '\n    ' + tag;
}
if (insertion) manifest = manifest.slice(0, manifestEnd + 1) + insertion + manifest.slice(manifestEnd + 1);

if (!manifest.includes('usesCleartextTraffic')) {
  manifest = manifest.replace('<application', '<application android:usesCleartextTraffic="true" android:networkSecurityConfig="@xml/network_security_config"');
}
fs.writeFileSync(manifestPath, manifest);

const xmlDir = path.resolve('android/app/src/main/res/xml');
fs.mkdirSync(xmlDir, { recursive: true });
fs.writeFileSync(path.join(xmlDir, 'network_security_config.xml'),
  '<?xml version="1.0" encoding="utf-8"?>\n' +
  '<network-security-config>\n' +
  '  <base-config cleartextTrafficPermitted="true">\n' +
  '    <trust-anchors><certificates src="system" /></trust-anchors>\n' +
  '  </base-config>\n' +
  '</network-security-config>\n');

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
  const packageLine = activitySource.split(/\r?\n/).find(line => line.trim().startsWith('package '));
  if (packageLine) packageName = packageLine.trim().slice(8).replace(/;$/, '').trim();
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
].join('\n');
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
  ].join('\n'));
} else {
  let activity = fs.readFileSync(activityPath, 'utf8');
  if (activityPath.endsWith('.kt')) {
    if (!activity.includes('LanDiscoveryPlugin::class.java')) {
      const lines = activity.split(/\r?\n/);
      if (!lines.some(line => line.trim() === 'import android.os.Bundle')) {
        const packageIndex = lines.findIndex(line => line.trim().startsWith('package '));
        lines.splice(packageIndex + 1, 0, '', 'import android.os.Bundle');
      }
      activity = lines.join('\n');
      const onCreate = /override\s+fun\s+onCreate\s*\(\s*savedInstanceState\s*:\s*Bundle\?\s*\)\s*\{/;
      if (onCreate.test(activity)) {
        activity = activity.replace(/(override\s+fun\s+onCreate\s*\(\s*savedInstanceState\s*:\s*Bundle\?\s*\)\s*\{)/,
          '$1\n        registerPlugin(LanDiscoveryPlugin::class.java)');
      } else {
        const close = activity.lastIndexOf('}');
        if (close < 0) throw new Error('Não foi possível localizar o corpo de MainActivity.kt');
        activity = activity.slice(0, close) +
          '\n    override fun onCreate(savedInstanceState: Bundle?) {\n' +
          '        registerPlugin(LanDiscoveryPlugin::class.java)\n' +
          '        super.onCreate(savedInstanceState)\n' +
          '    }\n' + activity.slice(close);
      }
    }
  } else if (!activity.includes('LanDiscoveryPlugin.class')) {
    if (!activity.includes('import android.os.Bundle')) {
      activity = activity.replace(/(package [^;]+;)/, '$1\n\nimport android.os.Bundle;');
    }
    const onCreate = /public\s+void\s+onCreate\s*\(\s*Bundle\s+savedInstanceState\s*\)\s*\{/;
    if (onCreate.test(activity)) {
      activity = activity.replace(onCreate, '$&\n        registerPlugin(LanDiscoveryPlugin.class);');
    } else {
      const close = activity.lastIndexOf('}');
      if (close < 0) throw new Error('Não foi possível localizar o corpo de MainActivity.java');
      activity = activity.slice(0, close) +
        '\n    @Override\n' +
        '    public void onCreate(Bundle savedInstanceState) {\n' +
        '        registerPlugin(LanDiscoveryPlugin.class);\n' +
        '        super.onCreate(savedInstanceState);\n' +
        '    }\n' + activity.slice(close);
    }
  }
  fs.writeFileSync(activityPath, activity);
}

console.log('Registered LanDiscovery in ' + activityPath + ' and enabled local HTTP/UDP discovery.');
