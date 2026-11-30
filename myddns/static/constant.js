const DNS_PROVIDERS = {
  alidns: {
    name: "Cst.alidns.name",
    idLabel: "AccessKey ID",
    secretLabel: "AccessKey Secret",
    helpHtml: "Cst.alidns.helpHtml"
  },
  aliesa: {
    name: "Cst.aliesa.name",
    idLabel: "AccessKey ID",
    secretLabel: "AccessKey Secret",
    helpHtml: "Cst.aliesa.helpHtml"
  },
  tencentcloud: {
    name: "Cst.tencentcloud.name",
    idLabel: "SecretId",
    secretLabel: "SecretKey",
    helpHtml: "Cst.tencentcloud.helpHtml"
  },
  dnspod: {
    name: "Cst.dnspod.name",
    idLabel: "ID",
    secretLabel: "Token",
    helpHtml: "Cst.dnspod.helpHtml"
  },
  cloudflare: {
    name: "Cst.cloudflare.name",
    idLabel: "",
    secretLabel: "Token",
    helpHtml: "Cst.cloudflare.helpHtml"
  },
  huaweicloud: {
    name: "Cst.huaweicloud.name",
    idLabel: "Access Key Id",
    secretLabel: "Secret Access Key",
    helpHtml: "Cst.huaweicloud.helpHtml"
  },
  callback: {
    name: "Cst.callback.name",
    idLabel: "URL",
    secretLabel: "RequestBody",
    helpHtml: "Cst.callback.helpHtml"
  },
  baiducloud: {
    name: "Cst.baiducloud.name",
    idLabel: "AccessKey ID",
    secretLabel: "AccessKey Secret",
    helpHtml: "Cst.baiducloud.helpHtml"
  },
  porkbun: {
    name: "Cst.porkbun.name",
    idLabel: "API Key",
    secretLabel: "Secret Key",
    helpHtml: "Cst.porkbun.helpHtml"
  },
  godaddy: {
    name: "Cst.godaddy.name",
    idLabel: "",
    secretLabel: "Personal Access Token",
    helpHtml: "Cst.godaddy.helpHtml"
  },
  namecheap: {
    name: "Cst.namecheap.name",
    idLabel: "",
    secretLabel: "Password",
    helpHtml: "Cst.namecheap.helpHtml"
  },
  namesilo: {
    name: "Cst.namesilo.name",
    idLabel: "",
    secretLabel: "Password",
    helpHtml: "Cst.namesilo.helpHtml"
  },
  vercel: {
    name: "Cst.vercel.name",
    idLabel: "",
    secretLabel: "Token",
    helpHtml: "Cst.vercel.helpHtml",
    extParamLabel: "Team ID",
    extParamHelpHtml: "Cst.vercel.extParamHelpHtml"
  },
  dynadot: {
    name: "Cst.dynadot.name",
    idLabel: "",
    secretLabel: "Password",
    helpHtml: "Cst.dynadot.helpHtml"
  },
  trafficroute: {
    name: "Cst.trafficroute.name",
    idLabel: "AccessKey",
    secretLabel: "SecretAccessKey",
    helpHtml: "Cst.trafficroute.helpHtml"
  },
  dynv6: {
    name: "Cst.dynv6.name",
    idLabel: "",
    secretLabel: "Token",
    helpHtml: "Cst.dynv6.helpHtml"
  },
  spaceship: {
    name: "Cst.spaceship.name",
    idLabel: "API Key",
    secretLabel: "API Secret",
    helpHtml: "Cst.spaceship.helpHtml"
  },
  dnsla: {
    name: "Cst.dnsla.name",
    idLabel: "APIID",
    secretLabel: "API Key",
    helpHtml: "Cst.dnsla.helpHtml"
  },
  nowcn: {
    name: "Cst.nowcn.name",
    idLabel: "AccessInstanceID",
    secretLabel: "AccessKeySecret",
    helpHtml: "Cst.nowcn.helpHtml"
  },
  eranet: {
    name: "Cst.eranet.name",
    idLabel: "AccessInstanceID",
    secretLabel: "AccessKeySecret",
    helpHtml: "Cst.eranet.helpHtml"
  },
  tnethk: {
    name: "Cst.tnethk.name",
    idLabel: "AccessInstanceID",
    secretLabel: "AccessKeySecret",
    helpHtml: "Cst.tnethk.helpHtml"
  },
  gcore: {
    name: "Cst.gcore.name",
    idLabel: "",
    secretLabel: "API Token",
    helpHtml: "Cst.gcore.helpHtml"
  },
  edgeone: {
    name: "Cst.edgeone.name",
    idLabel: "SecretId",
    secretLabel: "SecretKey",
    helpHtml: "Cst.edgeone.helpHtml"
  },
  name_com: {
    name: "Cst.name_com.name",
    idLabel: "username",
    secretLabel: "token",
    helpHtml: "Cst.name_com.helpHtml"
  },
  cloudns: {
    name: "Cst.cloudns.name",
    idLabel: "auth-id",
    secretLabel: "auth-password",
    helpHtml: "Cst.cloudns.helpHtml"
  },
  desec: {
    name: "Cst.desec.name",
    idLabel: "",
    secretLabel: "Token",
    helpHtml: "Cst.desec.helpHtml"
  },
};

const SVG_CODE = {
  success: `<svg viewBox="64 64 896 896" focusable="false" data-icon="check-circle" width="1em" height="1em" fill="#52c41a" aria-hidden="true"><path d="M512 64C264.6 64 64 264.6 64 512s200.6 448 448 448 448-200.6 448-448S759.4 64 512 64zm193.5 301.7l-210.6 292a31.8 31.8 0 01-51.7 0L318.5 484.9c-3.8-5.3 0-12.7 6.5-12.7h46.9c10.2 0 19.9 4.9 25.9 13.3l71.2 98.8 157.2-218c6-8.3 15.6-13.3 25.9-13.3H699c6.5 0 10.3 7.4 6.5 12.7z"></path></svg>`,
  info: `<svg viewBox="64 64 896 896" focusable="false" data-icon="info-circle" width="1em" height="1em" fill="#1677ff" aria-hidden="true"><path d="M512 64C264.6 64 64 264.6 64 512s200.6 448 448 448 448-200.6 448-448S759.4 64 512 64zm32 664c0 4.4-3.6 8-8 8h-48c-4.4 0-8-3.6-8-8V456c0-4.4 3.6-8 8-8h48c4.4 0 8 3.6 8 8v272zm-32-344a48.01 48.01 0 010-96 48.01 48.01 0 010 96z"></path></svg>`,
  warning: '<svg viewBox="64 64 896 896" focusable="false" data-icon="exclamation-circle" width="1em" height="1em" fill="#faad14" aria-hidden="true"><path d="M512 64C264.6 64 64 264.6 64 512s200.6 448 448 448 448-200.6 448-448S759.4 64 512 64zm-32 232c0-4.4 3.6-8 8-8h48c4.4 0 8 3.6 8 8v272c0 4.4-3.6 8-8 8h-48c-4.4 0-8-3.6-8-8V296zm32 440a48.01 48.01 0 010-96 48.01 48.01 0 010 96z"></path></svg>',
  error: '<svg viewBox="64 64 896 896" focusable="false" data-icon="close-circle" width="1em" height="1em" fill="#ff4d4f" aria-hidden="true"><path d="M512 64C264.6 64 64 264.6 64 512s200.6 448 448 448 448-200.6 448-448S759.4 64 512 64zm165.4 618.2l-66-.3L512 563.4l-99.3 118.4-66.1.3c-4.4 0-8-3.5-8-8 0-1.9.7-3.7 1.9-5.2l130.1-155L340.5 359a8.32 8.32 0 01-1.9-5.2c0-4.4 3.6-8 8-8l66.1.3L512 464.6l99.3-118.4 66-.3c4.4 0 8 3.5 8 8 0 1.9-.7 3.7-1.9 5.2L553.5 514l130 155c1.2 1.5 1.9 3.3 1.9 5.2 0 4.4-3.6 8-8 8z"></path></svg>'
}
