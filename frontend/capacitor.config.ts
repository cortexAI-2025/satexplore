import type { CapacitorConfig } from "@capacitor/cli";

const config: CapacitorConfig = {
  appId: "com.satexplore.app",
  appName: "SatExplore",
  webDir: "dist",
  server: {
    // Point to your backend when running on a real device
    // androidScheme: "https",
    // url: "http://YOUR_SERVER_IP:8000",  // Uncomment for live-reload dev
  },
  android: {
    buildOptions: {
      releaseType: "APK",
      keystorePath: "release-key.keystore",
      keystoreAlias: "satexplore",
    },
  },
  plugins: {
    Geolocation: {
      permissions: ["coarse", "fine"],
    },
    StatusBar: {
      style: "DARK",
      backgroundColor: "#0f1923",
    },
    SplashScreen: {
      launchShowDuration: 2000,
      backgroundColor: "#0f1923",
      androidSplashResourceName: "splash",
      showSpinner: false,
    },
  },
};

export default config;
