const http = require('http');
const port = process.env.PORT || 8080;
const portalUrl = process.env.PORTAL_URL || 'http://localhost:3000';
const server = http.createServer((req, res) => {
  const email = req.headers['x-forwarded-email'] || req.headers['x-auth-request-email'] || 'non transmis';
  const user = req.headers['x-forwarded-user'] || req.headers['x-auth-request-user'] || 'non transmis';
  const preferredUser = Array.isArray(user) ? user[0] : user;
  const preferredEmail = Array.isArray(email) ? email[0] : email;

  res.writeHead(200, {'Content-Type': 'text/html'});
  res.end(`<!doctype html>
<html>
  <head>
    <meta charset="utf-8">
    <title>Legacy App - Protected</title>
    <style>
      body{font-family:Inter,system-ui,Segoe UI,Arial,sans-serif;margin:40px;background:#f5f7fb;color:#141821}
      main{max-width:760px;padding:24px;border:1px solid #dce2ea;border-radius:8px;background:#fff}
      a{display:inline-flex;margin-top:18px;padding:10px 13px;border-radius:6px;background:#2457d6;color:#fff;font-weight:800;text-decoration:none}
      code{display:block;padding:10px;border-radius:6px;background:#f1f3f6;margin-top:6px}
    </style>
  </head>
  <body>
    <main>
      <h1>Legacy App - Protected</h1>
      <p>Si vous voyez cette page via <strong>localhost:4180</strong>, oauth2-proxy a valide la session SSO.</p>
      <p>Utilisateur transmis:</p>
      <code>${preferredUser}</code>
      <p>Email transmis:</p>
      <code>${preferredEmail}</code>
      <a href="${portalUrl}">Retour au portail</a>
    </main>
  </body>
</html>`);
});
server.listen(port, () => console.log(`Legacy app listening on ${port}`));
