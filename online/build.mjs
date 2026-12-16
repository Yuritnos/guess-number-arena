import {readFileSync as read,writeFileSync as write,mkdirSync,existsSync,readdirSync} from 'node:fs';
import {join} from 'node:path';
import {gzipSync} from 'node:zlib';
const mime={js:'text/javascript; charset=utf-8',html:'text/html; charset=utf-8',css:'text/css; charset=utf-8',svg:'image/svg+xml',py:'text/plain; charset=utf-8',webp:'image/webp',txt:'text/plain; charset=utf-8',bin:'application/octet-stream'};
const map={};
function add(p=''){
 for(const entry of readdirSync(join('public',p),{withFileTypes:true})){
  if(entry.name.startsWith('.'))continue;
  const key=p+'/'+entry.name;
  if(entry.isDirectory()){add(key);continue}
  const type=mime[key.split('.').at(-1)]||(entry.name.startsWith('LICENSE')?'text/plain':null);
  if(!type)throw Error('Unexpected public file: '+key);
  map[key]=[type,read(join('public',key)).toString('base64')];
 }
}
add();
const engine=read('public/engine.js','utf8').replace(/^export /gm,'');
const bundle=['const ASSETS='+JSON.stringify(map)+';', 'const AI='+read('ai.json','utf8')+';', engine, read('server.js','utf8')].join('\n');
mkdirSync('dist/server',{recursive:true});
write('dist/server/index.js',bundle);
if(existsSync('.openai/hosting.json')){
 mkdirSync('dist/.openai',{recursive:true});
 write('dist/.openai/hosting.json',read('.openai/hosting.json'));
}
const mod=await import('./dist/server/index.js');
if(typeof mod.default.fetch!=='function')throw Error('Invalid worker');
console.log('Assets:',Object.keys(map).length,'Bundle:',Buffer.byteLength(bundle),'Gzip:',gzipSync(bundle).length);
