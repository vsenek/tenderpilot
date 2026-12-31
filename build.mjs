import fs from 'node:fs';
import {createRequire} from 'node:module';
const require=createRequire(import.meta.url);
const assets = {};
for(const name of fs.readdirSync('public')){
  assets['/'+name]=fs.readFileSync('public/'+name,'utf8');
}
if(process.env.PILOT_PARSERS==='1'){
  for(const name of ['pdfjs-dist/build/pdf.min.mjs','pdfjs-dist/build/pdf.worker.min.mjs','pdfjs-dist/LICENSE']){
    assets['/'+name.split('/').pop()]=fs.readFileSync(require.resolve(name),'utf8');
  }
}
fs.mkdirSync('dist/server',{recursive:true});
fs.writeFileSync('dist/server/index.js','const assets='+JSON.stringify(assets)+';\n'+fs.readFileSync('worker.mjs','utf8'));
if(fs.existsSync('.openai/hosting.json')){
  fs.mkdirSync('dist/.openai',{recursive:true});
  fs.copyFileSync('.openai/hosting.json','dist/.openai/hosting.json');
}
