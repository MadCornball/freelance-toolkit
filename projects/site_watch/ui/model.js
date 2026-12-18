export function validateTargets(text){
    const urls=text.split(/\r?\n/).map(value=>value.trim()).filter(Boolean);
    if(!urls.length||urls.length>5||new Set(urls).size!==urls.length)throw Error('Enter 1–5 distinct URLs, one per line.');
    for(const value of urls){let url;try{url=new URL(value);}catch{throw Error('Enter complete HTTP(S) URLs.');}if(value.length>500||!['https:','http:'].includes(url.protocol)||url.username||url.password||url.search||url.hash||url.port&&!['80','443'].includes(url.port))throw Error('Use HTTP(S), standard ports and no credentials, query or fragment.');}
    return urls;
}
export function overview(runs){
    const latest=runs[0],checks=latest?.checks||[];
    const times=checks.map(c=>c.duration_ms).sort((a,b)=>a-b),middle=Math.floor(times.length/2);
    const median=times.length?(times.length%2?times[middle]:(times[middle-1]+times[middle])/2):0;
    const targets=new Map();
    for(const run of runs)for(const check of run.checks){const item=targets.get(check.url)||{total:0,healthy:0};item.total++;item.healthy+=Number(check.ok);targets.set(check.url,item);}
    return {total:checks.length,healthy:checks.filter(c=>c.ok).length,failed:checks.filter(c=>!c.ok).length,median,targets:[...targets].map(([url,data])=>({url,...data,success_rate:Math.round(data.healthy/data.total*100)}))};
}
export function simulate(urls,index=0){
    const checks=urls.map((url,i)=>{const failed=(i+index)%4===1;return {url,ok:!failed,status:failed?503:200,final_url:url,error:failed?'HTTP 503 (simulated)':null,duration_ms:80+((index*73+i*127)%620)};});
    return {id:crypto.randomUUID(),created_at:new Date().toISOString(),mode:'simulated',checks,summary:{total:checks.length,healthy:checks.filter(c=>c.ok).length}};
}
export function checksCsv(checks){
    const columns=['url','ok','status','duration_ms','error'];
    const cell=value=>{let text=String(value??'');if(/^\s*[=+\-@]/.test(text))text="'"+text;return '"'+text.replaceAll('"','""')+'"';};
    return '\uFEFF'+[columns,...checks.map(row=>columns.map(key=>row[key]))].map(row=>row.map(cell).join(',')).join('\r\n');
}
