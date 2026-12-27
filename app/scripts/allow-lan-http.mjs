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
    manifest = manifest.slice(0, end) + '\n    ' + permission + manifest.slice(end);
  }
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

const packageName = 'com.gustavogtm11.pubgdeck';
const javaDir = path.join(path.resolve('android/app/src/main'), 'java', ...packageName.split('.'));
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
].join(String.fromCharCode(10));
fs.writeFileSync(path.join(javaDir, 'LanDiscoveryPlugin.java'), pluginSource);

const mainActivity = path.join(javaDir, 'MainActivity.java');
if (fs.existsSync(mainActivity)) {
  let activity = fs.readFileSync(mainActivity, 'utf8');
  if (!activity.includes('LanDiscoveryPlugin.class')) {
    activity = activity.replace('super.onCreate(savedInstanceState);',
      'registerPlugin(LanDiscoveryPlugin.class);' + String.fromCharCode(10) + '        super.onCreate(savedInstanceState);');
    fs.writeFileSync(mainActivity, activity);
  }
} else {
  const activity = [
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
  ].join(String.fromCharCode(10));
  fs.writeFileSync(mainActivity, activity);
}
console.log('Enabled local HTTP and UDP discovery for the PUBG Deck Android app.');
