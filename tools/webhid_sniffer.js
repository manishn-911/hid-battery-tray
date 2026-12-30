(async () => {
  const devs = await navigator.hid.getDevices();
  console.log("Devices:", devs.map(d => ({
    name: d.productName,
    vid: "0x" + d.vendorId.toString(16).padStart(4, "0"),
    pid: "0x" + d.productId.toString(16).padStart(4, "0"),
    opened: d.opened,
    collections: d.collections.map(c => ({
      usagePage: "0x" + c.usagePage.toString(16),
      usage: "0x" + c.usage.toString(16)
    }))
  })));
  const origSend = HIDDevice.prototype.sendReport;
  HIDDevice.prototype.sendReport = function(id, data) {
    console.log("OUT", id, [...new Uint8Array(data)].map(b => b.toString(16).padStart(2, "0")).join(" "));
    return origSend.apply(this, arguments);
  };
  for (const d of devs) {
    if (!d.opened) await d.open().catch(() => {});
    d.addEventListener("inputreport", e => {
      console.log("IN", e.reportId, [...new Uint8Array(e.data.buffer)].map(b => b.toString(16).padStart(2, "0")).join(" "));
    });
  }
})();
