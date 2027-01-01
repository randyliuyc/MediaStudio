import { chromium } from 'playwright';
import fs from 'node:fs/promises';
import http from 'node:http';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { existsSync } from 'node:fs';
const here = path.dirname(fileURLToPath(import.meta.url));
const input = (await fs.readFile(path.join(here,'lines.txt'),'utf8')).trim().split('\n\n');
const fonts = process.env.ACADEMY_FONTS_DIR || '/Users/liuyongchao/Library/Application Support/MediaStudio/PrivateMedia/internal-selects/TotalLINK Suite 操作培训/字体/思源黑体CN';
const logoCandidates = [process.env.ACADEMY_LOGO, path.join(process.cwd(),'totallink-logo.png'), path.resolve(here,'../../../../../series/TotalLINK Suite 培训中心/assets/totallink-logo.png')].filter(Boolean);
const logoPath = logoCandidates.find(p => existsSync(p));
if (!logoPath) throw new Error('找不到 totallink-logo.png：请设置 ACADEMY_LOGO 或放到工作目录');
const files = {'/stage.html': path.join(here,'stage.html'),'/logo.png':logoPath};
for (const weight of ['m','b','h']) files['/shs-'+weight+'.otf'] = path.join(fonts,'shs-'+weight+'.otf');
const server=http.createServer(async(req,res)=>{
 const file=files[req.url];
 if (!file) return res.writeHead(404).end();
 res.setHeader('Content-Type',file.endsWith('.otf')?'font/otf':file.endsWith('.png')?'image/png':'text/html;charset=utf-8');
 res.end(await fs.readFile(file));
});
await new Promise(done=>server.listen(0,'127.0.0.1',done));
const browser=await chromium.launch({channel:'chrome',headless:true});
try {
 const page=await browser.newPage({viewport:{width:1920,height:1080}});
 await page.goto('http://127.0.0.1:'+server.address().port+'/stage.html');
 console.log(await page.evaluate(async()=>{
   for (const w of [500,700,900]) await document.fonts.load(w+' 40px SHS');
   return [...document.fonts].map(f=>[f.weight,f.status]);
 }));
 await fs.mkdir('frames',{recursive:true});
 let k=0;const storyboard=[];
 for(const [i,paragraph] of input.entries()) for (const [n,line] of paragraph.split('\n').entries()){
   const result=await page.evaluate(async([ch,n])=>{
     render(ch,n); await Promise.all([...document.images].map(im=>im.decode()));
     const els=[...document.querySelectorAll('.cell,.slot,.note,h1,.lane,.canvas,.question,.cell b,.tr,.tr>div,.sources,.hero,.hero p')];
     return els.filter(e=>e.scrollWidth>e.clientWidth+2 || e.scrollHeight>e.clientHeight+24 ||
       (e.closest('.canvas')&& e.getBoundingClientRect().bottom>769)).map(e=>[e.className,e.innerText.slice(0,40),e.getBoundingClientRect().bottom]);
   },[i+1,n]);
   storyboard.push(await page.evaluate(()=>{const txt=s=>document.querySelector(s)?.innerText||'';return [txt('h1'),txt('.note')||txt('aside .current')||txt('.kicker'),[...document.querySelectorAll('.selected,.cell.active')].map(el=>el.querySelector('b,div')?.innerText).filter(Boolean).join('、')]}))
   if(result.length)console.log('check',i+1,n,result);
   await page.screenshot({path:'frames/'+k+'.png'});
   k++;
 }
 await fs.writeFile('storyboard.json',JSON.stringify(storyboard)); console.log('frames',k);
} finally {await browser.close();server.close()}
