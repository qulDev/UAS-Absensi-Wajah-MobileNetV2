export function accountsEnabled() {
  return process.env.ACCOUNTS_ENABLED === "1";
}

export function mobileEnrollmentEnabled() {
  return accountsEnabled() && process.env.APP_ENV !== "server" && process.env.MOBILE_ENROLLMENT_DEMO === "1";
}

export function recognitionEnabled() {
  return accountsEnabled() && process.env.RECOGNITION_ENABLED === "1";
}
