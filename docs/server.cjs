// Serve only the public walkthrough assets.
const http = require('node:http');
const fs = require('node:fs');
const types = new Map([['index.html', 'text/html'], ['demo.mp4', 'video/mp4'], ['network.png', 'image/png']]);
http.createServer((req, res) => {
  const file = new URL(req.url, 'http://localhost').pathname.slice(1) || 'index.html';
  if (!types.has(file)) return res.writeHead(404).end();
  const body = fs.readFileSync(__dirname + '/' + file);
  res.writeHead(200, {'Content-Type': types.get(file), 'Content-Length': body.length});
  res.end(body);
}).listen(3000, '127.0.0.1');
