// Names for sketched mountains. Seeded, so a seed always gives the same name.
// Every name is built from real words in a mountain-naming tradition that
// suits the shape and landscape (English, French, Italian, German, Spanish),
// never from invented syllables, which can read as nonsense or as something
// unintended in a real language.
import { rng } from './noise.js';

const pick = (r, list) => list[Math.floor(r() * list.length) % list.length];

// English: descriptive names and surnames, as in the Rockies, Cascades and Lakes.
const EN_ADJ = ['Grey', 'Silver', 'Lantern', 'Raven', 'Cinder', 'Copper', 'Lonely', 'Morning', 'Evening', 'Sentinel',
  'Hawk', 'Cloud', 'Pilgrim', 'Hollow', 'Bright', 'Quiet', 'Storm', 'Ember', 'Juniper', 'Larch', 'Falcon', 'Heron'];
const EN_SURNAME = ['Hollis', 'Ashby', 'Calder', 'Merritt', 'Whitlock', 'Harlan', 'Pemberton', 'Avery', 'Sinclair',
  'Thorne', 'Fairweather', 'Kestrel', 'Lowell', 'Marlow', 'Ridley', 'Tamsin', 'Wren', 'Ellery'];
const EN_FORM = {
  horn: ['Spire', 'Tooth', 'Needle', 'Horn', 'Fang', 'Pinnacle'],
  cone: ['Cone', 'Dome', 'Crater', 'Butte'],
  ridge: ['Ridge', 'Crest', 'Range', 'Massif', 'Peak'],
  mesa: ['Table', 'Mesa', 'Butte', 'Bench', 'Tableland'],
};

// French (Alps): "Aiguille du Corbeau", "Dent des Brumes".
const FR = {
  horn: ['Aiguille', 'Dent', 'Pic', 'Bec'],
  cone: ['Puy', 'Mont', 'Pic'],
  ridge: ['Mont', 'Crête', 'Grande Arête'],
  mesa: ['Plateau', 'Table'],
};
const FR_OF = ['du Corbeau', 'du Loup', "de l'Aube", 'des Brumes', 'du Givre', "de l'Étoile", 'du Chamois', 'des Glaciers',
  'du Vent', 'de la Lune', 'des Aigles', 'du Silence', 'Rouge', 'Blanche', 'Noire'];

// Italian (Dolomites, Apennines): "Punta del Lupo", "Monte Alba".
const IT = {
  horn: ['Punta', 'Cima', 'Torre', 'Campanile'],
  cone: ['Monte', 'Cono', 'Vulcano'],
  ridge: ['Monte', 'Cresta', 'Cima'],
  mesa: ['Altopiano', 'Pala'],
};
const IT_OF = ['del Lupo', "dell'Alba", 'delle Nebbie', 'del Vento', 'della Luna', 'del Falco', 'delle Stelle', 'Bianca',
  'Rossa', 'Grigia', 'del Silenzio', 'del Camoscio'];

// German (Alps): compounds such as "Rabenhorn", "Nebelspitze".
const DE_FIRST = ['Raben', 'Nebel', 'Wolfs', 'Adler', 'Stern', 'Morgen', 'Abend', 'Silber', 'Eis', 'Wind', 'Gems', 'Mond'];
const DE_FORM = {
  horn: ['horn', 'spitze', 'zahn', 'nadel'],
  cone: ['kopf', 'kuppe', 'berg'],
  ridge: ['grat', 'kamm', 'berg', 'stock'],
  mesa: ['platte', 'tafel'],
};

// Spanish (Andes, Mexico): "Cerro del Cóndor", "Nevado Lucero", "Volcán Ceniza".
const ES = {
  horn: ['Cerro', 'Aguja', 'Picacho'],
  cone: ['Volcán', 'Cerro', 'Nevado'],
  ridge: ['Cerro', 'Nevado', 'Cordón'],
  mesa: ['Mesa', 'Meseta'],
};
const ES_OF = ['del Cóndor', 'Lucero', 'Ceniza', 'de la Aurora', 'del Viento', 'de las Nubes', 'Blanco', 'Colorado',
  'del Puma', 'de la Luna', 'Escondido', 'de las Estrellas'];

// Which traditions suit which landscape; English fits anywhere.
const TRADITIONS = {
  alpine: ['fr', 'it', 'de', 'en'], glacier: ['fr', 'de', 'en', 'es'], conifer: ['en', 'en', 'de'],
  granite: ['en', 'en', 'fr'], savanna: ['en'], fynbos: ['en'], desert: ['en', 'es'], rainforest: ['en', 'es'],
  volcanic: ['es', 'it', 'en'], polar: ['en'], temperate: ['en', 'de', 'it'], highland: ['en'],
};

function english(r, shape) {
  const form = pick(r, EN_FORM[shape] || EN_FORM.ridge);
  const style = r();
  if (style < 0.42) return 'Mount ' + pick(r, EN_SURNAME);
  if (style < 0.84) return pick(r, EN_ADJ) + ' ' + form;
  return 'The ' + form;   // "The Needle", "The Table"
}

/**
 * A plausible, fictional mountain name.
 * @param {number} seed
 * @param {{shape?: string, biome?: string}} [opts]
 */
export function mountainName(seed, opts = {}) {
  const r = rng('name:' + seed);
  const shape = EN_FORM[opts.shape] ? opts.shape : 'ridge';
  const tradition = pick(r, TRADITIONS[opts.biome] || ['en']);
  switch (tradition) {
    case 'fr': {
      const of = pick(r, FR_OF);
      const head = pick(r, FR[shape]);
      // feminine heads take the feminine adjectives; masculine heads keep "du/des" forms only
      const fem = head === 'Aiguille' || head === 'Dent' || head === 'Crête' || head === 'Grande Arête' || head === 'Table';
      if (/^(Rouge|Blanche|Noire)$/.test(of) && !fem) return head + ' ' + pick(r, ['du Corbeau', 'des Brumes', "de l'Aube"]);
      return head + ' ' + of;
    }
    case 'it': {
      const head = pick(r, IT[shape]);
      const of = pick(r, IT_OF);
      const fem = head === 'Punta' || head === 'Cima' || head === 'Torre' || head === 'Cresta' || head === 'Pala';
      if (/^(Bianca|Rossa|Grigia)$/.test(of)) return head + ' ' + (fem ? of : of.slice(0, -1) + 'o');
      return head + ' ' + of;
    }
    case 'de':
      { const w = pick(r, DE_FIRST) + pick(r, DE_FORM[shape]); return w.charAt(0) + w.slice(1).toLowerCase(); }
    case 'es': {
      const head = pick(r, ES[shape]);
      let of = pick(r, ES_OF);
      const fem = head === 'Aguja' || head === 'Mesa' || head === 'Meseta';
      if (fem && /^(Blanco|Colorado|Escondido)$/.test(of)) of = of.slice(0, -1) + 'a';
      return head + ' ' + of;
    }
    default:
      return english(r, shape);
  }
}
