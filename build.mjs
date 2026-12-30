import fs from 'node:fs';
const assets = {};
for(const name of fs.readdirSync('public')){
  assets['/'+name]=fs.readFileSync('public/'+name,'utf8');
}
fs.mkdirSync('dist/server',{recursive:true});
fs.writeFileSync('dist/server/index.js','const assets='+JSON.stringify(assets)+';\n'+fs.readFileSync('worker.mjs','utf8'));
