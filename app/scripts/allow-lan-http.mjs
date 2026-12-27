import fs from 'node:fs';
import path from 'node:path';

const manifestPath = path.resolve('android/app/src/main/AndroidManifest.xml');
let manifest = fs.readFileSync(manifestPath, 'utf8');

const manifestStart = manifest.indexOf('<manifest');
if (manifestStart < 0) throw new Error('Tag <manifest> não encontrada no AndroidManifest.xml.');
const manifestEnd = manifest.indexOf('>', manifestStart);
if (manifestEnd < 0) throw new Error('Tag <manifest> incompleta no AndroidManifest.xml.');

const internetPermission = '<uses-permission android:name="android.permission.INTERNET" />';
if (!manifest.includes('android.permission.INTERNET')) {
  manifest = manifest.slice(0, manifestEnd + 1) + '\n    ' + internetPermission + manifest.slice(manifestEnd + 1);
}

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

console.log('Android configured for direct HTTP connections to the Windows agent. No native LAN discovery plugin required.');
