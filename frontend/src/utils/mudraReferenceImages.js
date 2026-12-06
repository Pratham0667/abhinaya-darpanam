const referenceAssets = import.meta.glob('../../mudra_reference/*.png', {
  eager: true,
  query: '?url',
  import: 'default',
});

const imageUrlByFilename = Object.fromEntries(
  Object.entries(referenceAssets).map(([path, url]) => [
    path.split('/').pop().toLowerCase(),
    url,
  ])
);

export const MUDRA_REFERENCE_IMAGE_FILENAMES = Object.freeze({
  alapadmam: 'alapadma.png',
  aralam: 'arala.png',
  ardhachandran: 'ardhachandra.png',
  ardhapathaka: 'ardhapataka.png',
  bramaram: 'bramaram.png',
  chandrakala: 'chandrakala.png',
  chaturam: 'chaturam.png',
  hamsapaksha: 'hamsapaksha.png',
  hamsasyam: 'hamsasyam.png',
  kangulam: 'kangulam.png',
  kapith: 'kapith.png',
  katakamukha: 'katakamukha.png',
  katrimukha: 'katrimukha.png',
  mayura: 'mayura.png',
  mrigasirsha: 'mrigasirsha.png',
  mukulam: 'mukulam.png',
  mushti: 'mushti.png',
  padmakosha: 'padmakosha.png',
  pathaka: 'pataka.png',
  samdamsha: 'samdamsha.png',
  sarpasirsha: 'sarpasirsha.png',
  shukatundam: 'shukatundam.png',
  sikharam: 'shikaram.png',
  simhamukham: 'simhamukham.png',
  suchi: 'suchi.png',
  tamarachudam: 'tamrachudam.png',
  tripathaka: 'tripataka.png',
  trishulam: 'trishulam.png',
});

export function getMudraReferenceImage(slug) {
  if (typeof slug !== 'string') return null;
  const filename = MUDRA_REFERENCE_IMAGE_FILENAMES[slug.toLowerCase()];
  return filename ? imageUrlByFilename[filename] || null : null;
}
