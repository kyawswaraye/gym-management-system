type AppleAuthModule = {
  appleAuth: {
    performRequest(options: {
      requestedOperation: number;
      requestedScopes: number[];
    }): Promise<{ identityToken: string | null }>;
    Operation: { LOGIN: number };
    Scope: { EMAIL: number; FULL_NAME: number };
    Error: { CANCELED: string };
  };
};

export class AppleSignInCancelled extends Error {
  constructor() {
    super("Apple sign-in was cancelled.");
    this.name = "AppleSignInCancelled";
  }
}

export async function requestAppleIdToken(): Promise<string> {
  const loaded =
    (await import("@invertase/react-native-apple-authentication")) as AppleAuthModule;
  try {
    const response = await loaded.appleAuth.performRequest({
      requestedOperation: loaded.appleAuth.Operation.LOGIN,
      requestedScopes: [
        loaded.appleAuth.Scope.EMAIL,
        loaded.appleAuth.Scope.FULL_NAME,
      ],
    });
    if (!response.identityToken) {
      throw new Error("Apple did not return a sign-in token.");
    }
    return response.identityToken;
  } catch (error) {
    if (error instanceof AppleSignInCancelled) {
      throw error;
    }
    if (isCancelled(error, loaded.appleAuth.Error.CANCELED)) {
      throw new AppleSignInCancelled();
    }
    throw error;
  }
}

function isCancelled(error: unknown, cancelledCode: string): boolean {
  if (typeof error !== "object" || error === null || !("code" in error)) {
    return false;
  }
  return String(error.code) === cancelledCode;
}
