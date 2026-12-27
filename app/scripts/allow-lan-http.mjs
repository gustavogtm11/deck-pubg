import fs from 'node:fs';
import path from 'node:path';

const manifestPath = path.resolve('android/app/src/main/AndroidManifest.xml');
const manifest = fs.readFileSync(manifestPath, 'utf8');
const patched = manifest.replace(
  /<application\\b/,
  '<application android:usesCleartextTraffic="true" android:networkSecurityConfig="@xml/network_security_config"'
);
if (patched === manifest && !manifest.includes('usesCleartextTraffic')) {
  throw new Error('Could not patch Android application manifest for local HTTP connection.');
}
fs.writeFileSync(manifestPath, patched);
const xmlDir = path.resolve('android/app/src/main/res/xml');
fs.mkdirSync(xmlDir, { recursive: true });
fs.writeFileSync(path.join(xmlDir, 'network_security_config.xml'),
  '<?xml version="1.0" encoding="utf-8"?>\\n' +
  '<network-security-config>\\n' +
  '  <base-config cleartextTrafficPermitted="true">\\n' +
  '    <trust-anchors><certificates src="system" /></trust-anchors>\\n' +
  '  </base-config>\\n' +
  '</network-security-config>\\n');
console.log('Enabled HTTP access for the user-configured local Windows agent.');
