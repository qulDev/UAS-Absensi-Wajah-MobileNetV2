import { expect, test } from "bun:test";
import { invitationLink, isEnrollment, isReviewList } from "../src/app/(accounts)/enrollment-client";
import { mobileEnrollmentEnabled } from "../src/app/accounts-mode";

const id="8c0c8d62-5719-4c92-9cc4-8ecc488fed61";
const state={simulation:true,id,status:"mengambil_sampel",count:4,target:20,pose:"Sedikit ke kiri",remaining:3,expires_at:"2026-12-27T12:00:00Z"};

test("respons simulator memerlukan penanda, proses dan progres yang valid",()=>{
  expect(isEnrollment(state)).toBe(true);
  expect(isEnrollment({...state,simulation:false})).toBe(false);
  expect(isEnrollment({...state,count:21})).toBe(false);
  expect(isEnrollment({...state,id:"test"})).toBe(false);
  expect(isEnrollment({...state,status:"aktif"})).toBe(false);
  expect(isEnrollment({...state,status:"verifikasi",pose:null,count:19})).toBe(false);
  expect(isEnrollment({...state,status:"verifikasi",pose:null,count:20})).toBe(true);
});
test("antrean hanya menerima identitas contoh, dan tautan undangan tetap lokal",()=>{
  const item={id,name:"Contoh",nim:"TEST-1",account_id:1,status:"menunggu_admin",count:20,expires_at:state.expires_at};
  expect(isReviewList({simulation:true,items:[item],has_more:false})).toBe(true);
  expect(isReviewList({simulation:true,items:[{...item,nim:"12345"}],has_more:false})).toBe(false);
  const path="/mahasiswa/registrasi-wajah#"+"A".repeat(43);
  expect(invitationLink({simulation:true,link:path})).toBe(path);
  expect(invitationLink({simulation:true,link:"https://example.com"+path})).toBeNull();
  expect(invitationLink({simulation:false,link:path})).toBeNull();
});
test("demo mobile mati pada server dan membutuhkan dua opt-in",()=>{
  const keys=["APP_ENV","ACCOUNTS_ENABLED","MOBILE_ENROLLMENT_DEMO"] as const;
  const old=keys.map(key=>process.env[key]);
  try {
    process.env.APP_ENV="local";process.env.ACCOUNTS_ENABLED="1";process.env.MOBILE_ENROLLMENT_DEMO="1";
    expect(mobileEnrollmentEnabled()).toBe(true);
    process.env.APP_ENV="server";expect(mobileEnrollmentEnabled()).toBe(false);
    process.env.APP_ENV="local";process.env.ACCOUNTS_ENABLED="0";expect(mobileEnrollmentEnabled()).toBe(false);
    process.env.ACCOUNTS_ENABLED="1";process.env.MOBILE_ENROLLMENT_DEMO="0";expect(mobileEnrollmentEnabled()).toBe(false);
  } finally {keys.forEach((key,i)=>{if(old[i]===undefined)delete process.env[key];else process.env[key]=old[i];});}
});
