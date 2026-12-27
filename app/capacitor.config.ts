import type { CapacitorConfig } from '@capacitor/cli';

const config: CapacitorConfig = {
  appId: 'com.gustavogtm11.pubgdeck',
  appName: 'PUBG Deck',
  webDir: 'dist',
  bundledWebRuntime: false,
  android: {
    backgroundColor: '#111315'
  }
};

export default config;
