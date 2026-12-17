(() => {
 const key='smartConstructionData', legacyKey='smartConstructionDemo';
 const empty={companies:[],sites:[],materials:[],workers:[],attendance:[],transactions:[],progressHistory:[],issues:[],inspections:[],users:[],activities:[],notifications:[],user:null};
 const demoIds=new Set(['abc','xyz','kig','s1','s2','s3','s4','m1','m2','m3','m4','w1','w2','w3','w4','jean','supervisor','admin','storekeeper','inspector','worker','i1','i2','i3','IN-204','IN-203','n1','n2','n3']);
 function clone(x){return JSON.parse(JSON.stringify(x))}
 function cleanLegacy(old){const data={...clone(empty),...(old||{})};for(const k of Object.keys(empty)){if(Array.isArray(empty[k]))data[k]=Array.isArray(data[k])?data[k].filter(x=>!demoIds.has(String(x?.id))):[]}
  data.companies=data.companies.filter(x=>!['ABC Construction Ltd.','XYZ Contractors Ltd.','Kigali Engineering Ltd.'].includes(x.name));
  data.sites=data.sites.filter(x=>!['Kigali Heights','Gikondo Estate','Kicukiro Complex','Gasabo Residential Project'].includes(x.name));
  data.users=data.users.filter(x=>!['jean@abcconstruction.rw','supervisor@abcconstruction.rw','admin@abcconstruction.rw','storekeeper@abcconstruction.rw','inspector@construction.rw','worker@abcconstruction.rw'].includes(x.email));
  data.issues=data.issues.filter(x=>!demoIds.has(String(x?.id)));
  data.activities=data.activities.filter(x=>!demoIds.has(String(x?.id)));
  data.notifications=data.notifications.filter(x=>!demoIds.has(String(x?.id)));
  if(data.user&&demoIds.has(String(data.user.id)))data.user=null;
  return data;
 }
 function normalize(data){const out={...clone(empty),...(data||{})};for(const k of Object.keys(empty))if(Array.isArray(empty[k])&&!Array.isArray(out[k]))out[k]=[];return out}
 function get(){try{let raw=localStorage.getItem(key);if(raw)return normalize(JSON.parse(raw));const legacy=localStorage.getItem(legacyKey);if(legacy){const migrated=cleanLegacy(JSON.parse(legacy));save(migrated);return migrated}return clone(empty)}catch{return clone(empty)}}
 function save(data){localStorage.setItem(key,JSON.stringify(normalize(data)));window.dispatchEvent(new CustomEvent('demo:data-changed'))}
 window.Store={get,save,empty:clone(empty),reset(){save(clone(empty));return get()},id(){return crypto.randomUUID?crypto.randomUUID():String(Date.now()+Math.random())},today(){return new Date().toISOString().slice(0,10)}};
})();
