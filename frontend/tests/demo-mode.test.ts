import { expect, test } from "bun:test";
import { demoEnabled } from "../src/app/demo-mode";

test("simulasi hanya aktif dengan izin eksplisit di lingkungan lokal", () => {
  const app = process.env.APP_ENV;
  const flag = process.env.REGISTRATION_DEMO;
  try {
    delete process.env.APP_ENV;
    delete process.env.REGISTRATION_DEMO;
    expect(demoEnabled()).toBe(false);
    process.env.REGISTRATION_DEMO = "0";
    expect(demoEnabled()).toBe(false);
    process.env.REGISTRATION_DEMO = "1";
    expect(demoEnabled()).toBe(true);
    process.env.APP_ENV = "server";
    expect(demoEnabled()).toBe(false);
  } finally {
    if (app === undefined) delete process.env.APP_ENV;
    else process.env.APP_ENV = app;
    if (flag === undefined) delete process.env.REGISTRATION_DEMO;
    else process.env.REGISTRATION_DEMO = flag;
  }
});
