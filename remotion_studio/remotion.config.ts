import { Config } from "@remotion/cli/config";

// إعدادات الرندر: جودة عالية، 1080p، بدون وميض
Config.setVideoImageFormat("jpeg");
Config.setOverwriteOutput(true);
Config.setChromiumOpenGlRenderer("angle"); // استقرار أعلى في الرندر غير المرئي
