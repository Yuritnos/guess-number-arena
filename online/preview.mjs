import {createServer} from 'node:http';
import {DatabaseSync} from 'node:sqlite';
import {readFileSync} from 'node:fs';
import site from './dist/server/index.js';
const sqlite=new DatabaseSync(':memory:');
sqlite.exec(readFileSync('drizzle/0000_arena.sql','utf8'));
const DB={
 prepare(sql){
  const query=sqlite.prepare(sql);
  let args=[];
  return {bind(...values){args=values;return this},first(){return query.get(...args)},all(){return {results:query.all(...args)}},run(){return {meta:query.run(...args)}}};
 }
};
const port=Number(process.env.PORT||8327);
createServer(async(req,res)=>{
 try{
  const body=[];for await(const chunk of req)body.push(chunk);
  const request=new Request('http://'+req.headers.host+req.url,{headers:req.headers,method:req.method,body:body.length?Buffer.concat(body):undefined});
  const response=await site.fetch(request,{DB});
  res.writeHead(response.status,Object.fromEntries(response.headers));res.end(Buffer.from(await response.arrayBuffer()));
 }catch(e){console.error(e.message);res.writeHead(500);res.end('Server error')}
}).listen(port,'127.0.0.1',()=>console.log('Local: http://127.0.0.1:'+port));
