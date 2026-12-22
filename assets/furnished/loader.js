import {fetchAsset} from './motion.js';

export async function asset(url) {
  const response = await fetchAsset(url);
  if (!response.ok) throw Error('Download failed ('+response.status+').');
  if (!url.endsWith('.gz')) return response;
  const blob = await response.blob();
  const magic = new Uint8Array(await blob.slice(0,2).arrayBuffer());
  const stream = magic[0]===31 && magic[1]===139 ?
    blob.stream().pipeThrough(new DecompressionStream('gzip')) : blob.stream();
  return new Response(stream);
}

export async function json(url) {
  return (await asset(url)).json();
}

export async function readScene(room, model, media, files = "./furnished/") {
  const base = media+'scene/';
  const doc = await json(base+room+'.gz');
  // A shared buffer holds each distinct mesh field once, in its native
  // precision. Cache it across layouts using the browser's HTTP cache.
  const libraries = new Map();
  const downloads = doc.libraries.map(async name => {
    const buffer = await asset(base+name+'.bin.gz');
    libraries.set(name, await buffer.arrayBuffer());
  });
  if (doc.textureLibrary) {
    downloads.push(json(base+doc.textureLibrary+'.gz').then(textures=>{
      doc.textures = Object.fromEntries(doc.textures.map(name=>[name,textures[name]]));
    }));
  }
  await Promise.all(downloads);
  for (const mesh of Object.values(doc.meshes)) {
    for (const [key, [bank, offset, count]] of Object.entries(mesh)) {
      const Type = key === 'faces' ? Uint32Array : Float32Array;
      mesh[key] = new Type(libraries.get(bank), offset, count);
    }
  }
  Object.assign(doc.shots, model.extraViews);
  const group=model.group;
  doc.environment=media+'env/'+group+'.hdr';
  if (model.light) doc.light=files+'light/'+group+'.webp';
  if (model.bounce) {
    doc.bounce=await (await asset(files+'light/'+group+'.gz')).arrayBuffer();
  }
  if (model.bay) {
    const data=await (await asset(files+'light/'+group+'-bay.gz')).arrayBuffer();
    doc.bay={...model.bay, data};
  }
  const bank=model.reflections;
  if (bank) {
    doc.reflections=await (await asset(media+'env/'+bank+'.gz')).arrayBuffer();
  }
  if (group==='wafer') {
    // The XETCH panel already carries its pump legend.
    doc.solids=doc.solids.filter(g=>g.name!=='pump_legend');
  }
  if (group==='screw') {
    const machined=await json(base+'optical-detail.gz');
    for (const mesh of Object.values(machined)) {
      mesh.verts=Float32Array.from(mesh.verts);
      mesh.faces=Uint32Array.from(mesh.faces);
      if (mesh.normals) mesh.normals=Float32Array.from(mesh.normals);
    }
    // Use the drilled shaft and the tap profile from the Cycles model.
    const shaft=doc.solids.find(g=>g.name==='optical_post');
    doc.meshes[shaft.mesh]=machined.post;
    doc.solids=doc.solids.filter(g=>!g.name.startsWith('post_bore'));
    doc.tap=machined.tap;
  }
  return doc;
}
