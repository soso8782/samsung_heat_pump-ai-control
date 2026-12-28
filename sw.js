// Service worker pre Web Push. Bez cachovania.
// Verzia: zmena tohto riadku vynuti aktualizaciu service workera (v2.2: jazyky webu, novy ui.html).
var SW_VERSION = "4.3.5";
// iOS vyzaduje showNotification pri KAZDOM push (ziadne tiche pushe).
self.addEventListener("install", function () {
  self.skipWaiting();
});

self.addEventListener("activate", function (event) {
  event.waitUntil(self.clients.claim());
});

self.addEventListener("push", function (event) {
  var d = null;
  try {
    if (event.data) d = event.data.json();
  } catch (e) {
    d = null;
  }
  if (!d || typeof d !== "object") d = {};
  var title = d.title || "Heat Pump AI";
  var opts = {
    body: d.body || "",
    icon: "/icon-192.png",
    badge: "/favicon.png",
    data: { url: d.url || "/" }
  };
  if (d.tag) opts.tag = d.tag;
  try {
    if (typeof d.badge === "number" && self.navigator && self.navigator.setAppBadge) {
      self.navigator.setAppBadge(d.badge).catch(function () {});
    }
  } catch (e) {}
  event.waitUntil(self.registration.showNotification(title, opts));
});

self.addEventListener("notificationclick", function (event) {
  event.notification.close();
  var scope = new URL(self.registration.scope);
  var url = new URL((event.notification.data && event.notification.data.url) || "/", scope);
  if (url.origin !== scope.origin || url.pathname !== scope.pathname) url = scope;
  event.waitUntil((async function () {
    var list = await self.clients.matchAll({ type: "window", includeUncontrolled: true });
    for (var c of list) {
      var current = new URL(c.url);
      if (current.origin !== scope.origin || ![scope.pathname, scope.pathname + "index.html"].includes(current.pathname)) continue;
      try {
        if (current.href !== url.href) {
          c = await c.navigate(url.href);
          if (!c) continue;
        }
        return await c.focus();
      } catch (e) {
        // If the app window closed or navigation failed, open the link below.
      }
    }
    return self.clients.openWindow(url.href);
  })());
});
