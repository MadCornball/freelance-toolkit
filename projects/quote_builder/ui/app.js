import {validateQuote,proposalHtml,sample} from './model.js';
const $=id=>document.getElementById(id),fields=['title','sender','client','reference','currency','valid_until','notes','theme'];
const draftKey='project-lab-quote-draft-v1';let timer;
function fail(error){$('error').textContent=error.message;$('error').hidden=false;for(const id of ['print','html','json'])$(id).disabled=true;}
function notice(text){$('success').textContent=text;$('success').hidden=false;}
function addItem(item={description:'',quantity:'1',unit_price:'1'}){
    if($('items').children.length>=100)throw Error('Maximum: 100 line items.');
    const row=document.createElement('div');row.className='line-item';
    const create=(label,key,type)=>{const wrapper=document.createElement('label');wrapper.textContent=label;const input=document.createElement('input');input.type=type;input.dataset.key=key;input.value=item[key];if(type==='number'){input.min='0.001';input.step='0.001';}else input.maxLength=300;wrapper.append(input);return wrapper;};
    row.append(create('Deliverable','description','text'));const numbers=document.createElement('div');numbers.className='line-numbers';numbers.append(create('Quantity','quantity','number'),create('Unit price','unit_price','number'));const remove=document.createElement('button');remove.type='button';remove.className='secondary';remove.textContent='Remove';remove.addEventListener('click',()=>{row.remove();schedule();});numbers.append(remove);row.append(numbers);$('items').append(row);
}
function read(){return {...Object.fromEntries(fields.map(key=>[key,$(key).value])),items:[...$('items').children].map(row=>Object.fromEntries([...row.querySelectorAll('input')].map(input=>[input.dataset.key,input.value])))};}
function set(data){const validated=validateQuote(data);for(const key of fields)$(key).value=validated[key];$('items').replaceChildren();validated.items.forEach(addItem);update();}
function update(){clearTimeout(timer);try{const data=read(),validated=validateQuote(data);$('preview').srcdoc=proposalHtml(data);$('total').textContent=`${validated.total} ${validated.currency}`;$('error').hidden=true;for(const id of ['print','html','json'])$(id).disabled=false;return data;}catch(error){fail(error);return null;}}
function schedule(){clearTimeout(timer);timer=setTimeout(update,250);}
document.querySelector('.editor').addEventListener('input',schedule);document.querySelector('.editor').addEventListener('change',schedule);
$('add').addEventListener('click',()=>{try{addItem();schedule();}catch(error){fail(error);}});$('update').addEventListener('click',update);$('sample').addEventListener('click',()=>{set(structuredClone(sample));notice('Fictional sample restored; saved draft was not changed.');});
function download(content,type,name){const url=URL.createObjectURL(new Blob([content],{type}));const link=document.createElement('a');link.href=url;link.download=name;link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}
$('html').addEventListener('click',()=>{const data=update();if(data)download(proposalHtml(data),'text/html','proposal.html');});
$('json').addEventListener('click',()=>{const data=update();if(data)download(JSON.stringify(data,null,2),'application/json','proposal.json');});
$('print').addEventListener('click',()=>{const data=update();if(data)$('preview').addEventListener('load',()=>{try{$('preview').contentWindow.focus();$('preview').contentWindow.print();}catch(error){fail(error);}},{once:true});});
$('save').addEventListener('click',()=>{try{const data=update();if(!data)return;localStorage.setItem(draftKey,JSON.stringify(data));notice('Draft saved on this device.');}catch(error){fail(error);}});
$('load').addEventListener('click',()=>{try{const text=localStorage.getItem(draftKey);if(!text)throw Error('No saved draft on this device.');set(JSON.parse(text));notice('Saved draft loaded.');}catch(error){fail(error);}});
$('delete').addEventListener('click',()=>{try{localStorage.removeItem(draftKey);notice('Saved draft deleted; the current editor is unchanged.');}catch(error){fail(error);}});
$('import').addEventListener('change',async event=>{try{const file=event.target.files[0];if(!file)return;if(file.size>100*1024)throw Error('Maximum JSON file size: 100 KB.');set(JSON.parse(await file.text()));notice('Proposal imported. Save draft if you want to keep it on this device.');}catch(error){fail(error);}finally{event.target.value='';}});
set(structuredClone(sample));
