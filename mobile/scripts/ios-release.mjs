import { spawnSync } from "node:child_process";
import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";

import { parseReleaseApiBaseUrl } from "./android-release.mjs";

const root = resolve(import.meta.dirname, "..");
const iosDir = resolve(root, "ios");
const envLocalPath = resolve(root, "src/config/env.local.ts");
const releaseEnvPath = resolve(root, ".env.release");
const signingPath = resolve(iosDir, "Config/Signing.local.xcconfig");
const googlePlistPath = resolve(iosDir, "GymMember/GoogleService-Info.plist");
const workspacePath = resolve(iosDir, "GymMember.xcworkspace");

function fail(message) {
  process.stderr.write(`${message}\n`);
  process.exit(1);
}

function readArgument(argv) {
  const index = argv.indexOf("--api");
  if (index === -1) {
    return undefined;
  }
  const value = argv[index + 1];
  if (!value || value.startsWith("-")) {
    throw new Error("Pass the API origin after --api.");
  }
  return value;
}

function readReleaseEnvFile(path) {
  if (!existsSync(path)) {
    return undefined;
  }
  let found;
  for (const line of readFileSync(path, "utf8").split("\n")) {
    const trimmed = line.trim();
    if (!trimmed || trimmed.startsWith("#") || trimmed.startsWith("//")) {
      continue;
    }
    const separator = trimmed.indexOf("=");
    if (separator < 1) {
      throw new Error("Each .env.release line must be KEY=VALUE.");
    }
    const key = trimmed.slice(0, separator).trim();
    const value = trimmed.slice(separator + 1).trim();
    if (key !== "API_BASE_URL") {
      throw new Error(`Unsupported .env.release key: ${key}`);
    }
    found = value;
  }
  return found;
}

function resolveRawApiBaseUrl(argv) {
  const fromArgument = readArgument(argv);
  if (fromArgument) {
    return fromArgument;
  }
  const fromEnvironment = process.env.API_BASE_URL?.trim();
  if (fromEnvironment) {
    return fromEnvironment;
  }
  return readReleaseEnvFile(releaseEnvPath);
}

function readDotEnvValue(path, key) {
  if (!existsSync(path)) {
    return "";
  }
  for (const line of readFileSync(path, "utf8").split("\n")) {
    const trimmed = line.trim();
    if (!trimmed || trimmed.startsWith("#")) {
      continue;
    }
    const separator = trimmed.indexOf("=");
    if (separator < 1) {
      continue;
    }
    if (trimmed.slice(0, separator).trim() !== key) {
      continue;
    }
    return trimmed.slice(separator + 1).trim();
  }
  return "";
}

export function readDevelopmentTeam(source) {
  let team = "";
  for (const line of source.split("\n")) {
    const trimmed = line.trim();
    if (!trimmed || trimmed.startsWith("#") || trimmed.startsWith("//")) {
      continue;
    }
    const separator = trimmed.indexOf("=");
    if (separator < 1) {
      throw new Error("Each Signing.local.xcconfig line must be KEY = VALUE.");
    }
    const key = trimmed.slice(0, separator).trim();
    const value = trimmed.slice(separator + 1).trim();
    if (key !== "DEVELOPMENT_TEAM") {
      throw new Error(`Unsupported Signing.local.xcconfig key: ${key}`);
    }
    team = value;
  }
  if (!/^[A-Z0-9]{10}$/.test(team)) {
    throw new Error(
      "Set DEVELOPMENT_TEAM in ios/Config/Signing.local.xcconfig to the 10-character Apple team id.",
    );
  }
  return team;
}

function releaseEnvSource(apiBaseUrl) {
  const envPath = resolve(root, ".env");
  const webClientId = readDotEnvValue(envPath, "GOOGLE_WEB_CLIENT_ID");
  const iosClientId = readDotEnvValue(envPath, "GOOGLE_IOS_CLIENT_ID");
  return `/** Generated for this iOS release bundle. ios-release.mjs restores the previous file. */
export const localEnv = {
  API_BASE_URL: ${JSON.stringify(apiBaseUrl)},
  APP_ENV: "release",
  GOOGLE_WEB_CLIENT_ID: ${JSON.stringify(webClientId)},
  GOOGLE_IOS_CLIENT_ID: ${JSON.stringify(iosClientId)},
} as const;
`;
}

function exportOptions(teamId) {
  return `<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
	<key>destination</key>
	<string>export</string>
	<key>method</key>
	<string>app-store-connect</string>
	<key>signingStyle</key>
	<string>automatic</string>
	<key>teamID</key>
	<string>${teamId}</string>
	<key>uploadSymbols</key>
	<true/>
</dict>
</plist>
`;
}

function runXcodebuild(args) {
  const result = spawnSync("xcodebuild", args, {
    cwd: iosDir,
    stdio: "inherit",
  });
  if (result.error) {
    process.stderr.write(`${result.error.message}\n`);
    return 1;
  }
  return result.status ?? 1;
}

function main() {
  if (!existsSync(workspacePath)) {
    fail(
      "GymMember.xcworkspace is missing. From mobile/ios, run bundle exec pod install.",
    );
  }
  if (!existsSync(googlePlistPath)) {
    fail(
      "Place GoogleService-Info.plist at ios/GymMember/GoogleService-Info.plist before an App Store archive. The file stays gitignored.",
    );
  }
  if (!existsSync(signingPath)) {
    fail(
      "Copy ios/Config/Signing.local.xcconfig.example to ios/Config/Signing.local.xcconfig and set DEVELOPMENT_TEAM.",
    );
  }

  let apiBaseUrl;
  let teamId;
  try {
    apiBaseUrl = parseReleaseApiBaseUrl(
      resolveRawApiBaseUrl(process.argv.slice(2)),
    );
    teamId = readDevelopmentTeam(readFileSync(signingPath, "utf8"));
  } catch (error) {
    const message = error instanceof Error ? error.message : String(error);
    fail(
      `${message}\nPass API_BASE_URL=https://api.example.com, npm run ios:release -- --api https://api.example.com, or write mobile/.env.release.`,
    );
  }

  const buildNumber = process.env.IOS_BUILD_NUMBER?.trim();
  if (buildNumber && !/^[1-9][0-9]*$/.test(buildNumber)) {
    fail(
      "IOS_BUILD_NUMBER must be a positive integer. Each App Store upload needs a new build number.",
    );
  }

  const original = readFileSync(envLocalPath, "utf8");
  writeFileSync(envLocalPath, releaseEnvSource(apiBaseUrl));
  const exportDir = resolve(iosDir, "build/export");
  const archivePath = resolve(iosDir, "build/GymMember.xcarchive");
  const exportPlistPath = resolve(iosDir, "build/ExportOptions.plist");
  mkdirSync(resolve(iosDir, "build"), { recursive: true });
  writeFileSync(exportPlistPath, exportOptions(teamId));

  const archiveArgs = [
    "-workspace",
    "GymMember.xcworkspace",
    "-scheme",
    "GymMember",
    "-configuration",
    "Release",
    "-destination",
    "generic/platform=iOS",
    "-archivePath",
    archivePath,
    "archive",
    `DEVELOPMENT_TEAM=${teamId}`,
  ];
  if (buildNumber) {
    archiveArgs.push(`CURRENT_PROJECT_VERSION=${buildNumber}`);
  }

  let status = 0;
  try {
    status = runXcodebuild(archiveArgs);
    if (status === 0) {
      status = runXcodebuild([
        "-exportArchive",
        "-archivePath",
        archivePath,
        "-exportPath",
        exportDir,
        "-exportOptionsPlist",
        exportPlistPath,
      ]);
    }
  } finally {
    writeFileSync(envLocalPath, original);
  }
  if (status !== 0) {
    process.exit(status);
  }
  process.stdout.write(`App Store IPA: ${exportDir}\n`);
}

if (
  process.argv[1] &&
  import.meta.url === pathToFileURL(process.argv[1]).href
) {
  main();
}
