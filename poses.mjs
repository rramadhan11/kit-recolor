// Joints and poses of the built-in models. A pose only turns parts around their joints, so paint stays where it is.
//
// bones: name -> { parent, at, parts, level, still }, parents first. `at` is the joint in the units of the GLB file (Y up, the
// model faces +Z, its left is +X) and `parts` matches the names of the parts that move with it.
// poses: bone -> [x, y, z] in degrees, from how the file stands. -x lifts a limb to the front, +x to the back; for limbs on
// both sides +y turns and +z lifts outwards. A `level` bone counts from the floor instead of from its parent. `lift` is how
// high the model floats; `still` parts stay on the floor.
const SIDES = [['kiri', 1], ['kanan', -1]];

const both = bones => Object.fromEntries(SIDES.flatMap(([side, s]) => Object.entries(bones(side, s)).map(([name, bone]) =>
  [`${name} ${side}`, { ...bone, mirror: s < 0 }])));

const badak = {
  bones: {
    pinggul: { at: [0, 8.9, 0], parts: /^(Panggul|Pelat selangkangan|Poros pinggang|(Batang hidrolik|Hidrolik|Selang) perut .*)$/ },
    dada: { parent: 'pinggul', at: [0, 9.75, 0], parts: /^(Perut|Rangka dada|Palka kokpit|Pegangan palka|Pelat kerah tengah|Leher|Ransel|(Zirah dada|Rusuk|Rumah bahu|Kerah|Kabel leher|Tangki|Klem tangki|Knalpot|Sirip pendingin|Selang ransel|Dudukan sayap) \S+|Pendorong \S+ (luar|dalam))$/ },
    kepala: { parent: 'dada', at: [0, 13.9, 0], parts: /^(Helm|Celah mata|Lensa mata|Alis .*|Moncong|Cula (depan|belakang|dahi)|Antena.*|Topeng|Dagu|Hidung|Jambul|(Bingkai s|S)ensor (dahi|telinga).*|Mata k(iri|anan)|Pelindung (pipi .*|tengkuk)|Daun telinga .*)$/ },
    ...both((side, s) => {
      const arm = s > 0 ? { elbow: [3.62, 9.95, -.35], wrist: [3.78, 7.75, .72] } : { elbow: [-3.7, 10, -.72], wrist: [-3.5, 8.78, 1.35] };
      const leg = s > 0 ? { knee: [1.72, 5.35, .32], ankle: [1.98, 1.42, -.18] } : { knee: [-1.86, 5.35, .12], ankle: [-2.2, 1.42, -.4] };
      const parts = (names, more = '') => new RegExp(`^((${names}) ${side}${more})$`);
      return {
        bahu: { parent: `dada`, at: [3 * s, 12.75, -.1], parts: parts('Isi pelindung bahu|Zirah bahu \\d') },
        lengan: { parent: `dada`, at: [3 * s, 12.75, -.1], parts: parts('Sendi bahu|Rangka lengan atas|Lengan atas|Siku|Hidrolik lengan|Batang hidrolik lengan') },
        siku: { parent: `lengan ${side}`, at: arm.elbow, parts: parts('Rangka lengan bawah|Lengan bawah|Pelindung siku|Gelang', s > 0 ? '|.* perisai|Perisai .*' : '') },
        tangan: { parent: `siku ${side}`, at: arm.wrist, level: true, parts: parts('Telapak|Pelindung tangan|Jari|Jempol', s < 0 ? '|.* (senapan|laras|moncong)|Laras|Magasin|Dudukan bidik|Teropong|Lensa teropong' : '') },
        'rok depan': { parent: 'pinggul', at: [.98 * s, 9.45, 1.02], parts: parts('Rok depan (atas|bawah)') },
        'rok samping': { parent: 'pinggul', at: [1.5 * s, 9.35, -.02], parts: parts('Rok samping (atas|bawah)') },
        'rok belakang': { parent: 'pinggul', at: [.66 * s, 9.4, -1], parts: parts('Rok belakang') },
        paha: { parent: 'pinggul', at: [1.32 * s, 8.55, 0], parts: parts('Sendi pinggul|Rangka paha|Paha|Pelat paha luar|Sendi lutut') },
        lutut: { parent: `paha ${side}`, at: leg.knee, parts: parts('Pelindung lutut|Rangka betis|Betis (depan|belakang)|Pelat betis luar|(Batang hidrolik|Hidrolik) (depan|belakang)', `|Pendorong betis ${side} (luar|dalam)`) },
        kaki: { parent: `lutut ${side}`, at: leg.ankle, level: true, parts: parts('Mata kaki|Tapak|Punggung kaki|Tumit|Jari kaki \\d|Pelindung mata kaki (luar|dalam)') },
        sayap: { parent: 'dada', at: [1.3 * s, 12.7, -3.25], parts: parts('(Rangka|Sendi|Zirah|Cula|Hidrolik|Batang hidrolik) sayap.*|Bulu .*') },
      };
    }),
  },
  poses: {
    shoot: {
      dada: [0, 30, 0], kepala: [0, -28, 0],
      'lengan kanan': [-66, 0, 6], 'siku kanan': [-20, 0, 0], 'tangan kanan': [0, 0, 0], 'bahu kanan': [-34, 0, 8],
      'lengan kiri': [22, 0, 24], 'siku kiri': [-58, 0, 0], 'bahu kiri': [6, 0, 14],
      'paha kanan': [-44, 6, 6], 'lutut kanan': [52, 0, 0], 'kaki kanan': [0, 6, 0],
      'paha kiri': [26, 16, 12], 'lutut kiri': [2.9, 0, 0], 'kaki kiri': [0, 26, 0],
      'rok depan kanan': [-34, 0, 0], 'rok belakang kiri': [16, 0, 0], 'rok samping kiri': [0, 0, 10], 'rok samping kanan': [0, 0, 6],
      'sayap kiri': [0, 0, 14], 'sayap kanan': [0, 0, 8],
    },
    hover: {
      lift: 3.2, pinggul: [10, 0, 0], kepala: [-12, 0, 0],
      'lengan kanan': [-14, 0, 20], 'siku kanan': [-10, 0, 0], 'bahu kanan': [0, 0, 14],
      'lengan kiri': [14, 0, 26], 'siku kiri': [-20, 0, 0], 'bahu kiri': [0, 0, 16],
      'paha kanan': [-34, 0, 4], 'lutut kanan': [58, 0, 0], 'kaki kanan': [48, 0, 0],
      'paha kiri': [12, 0, 6], 'lutut kiri': [24, 0, 0], 'kaki kiri': [58, 0, 0],
      'rok depan kanan': [-26, 0, 0], 'rok belakang kiri': [12, 0, 0], 'rok samping kiri': [0, 0, 6], 'rok samping kanan': [0, 0, 6],
      'sayap kiri': [0, 0, 42], 'sayap kanan': [0, 0, 42],
    },
    land: {
      pinggul: [28, 0, 0], dada: [30, 20, -14], kepala: [-46, -14, 14],
      'lengan kiri': [-60, 0, 0], 'siku kiri': [26, 0, 0], 'bahu kiri': [-30, 0, 4],
      'lengan kanan': [34, 0, 44], 'siku kanan': [-14, 0, 0], 'tangan kanan': [0, 16, 0], 'bahu kanan': [8, 0, 28],
      'paha kanan': [-116.5, 8, 10], 'lutut kanan': [100.5, 0, 0], 'kaki kanan': [0, 10, 0],
      'paha kiri': [-14, 8, 8], 'lutut kiri': [80, 0, 0], 'kaki kiri': [45, 8, 0],
      'rok depan kanan': [-94, 0, 0], 'rok depan kiri': [-30, 0, 0], 'rok samping kiri': [0, 0, 8], 'rok samping kanan': [0, 0, 18],
      'sayap kiri': [-30, 0, 42], 'sayap kanan': [-30, 0, 42],
    },
  },
};

const burungHantu = {
  bones: {
    badan: { at: [0, 2.1, 0], parts: /^(Badan|Kerah|Leher|Sabuk|Gesper|Lampu dada|Sisik dada .*|Ransel|Pendorong .*|Ekor \d|Rok .*)$/ },
    kepala: { parent: 'badan', at: [0, 3.95, 0], parts: /^(Kepala|(Lingkar|Punggung) kepala|Kisi belakang \d|Jambul|(Cakram wajah|Bingkai mata|Lensa mata|Kelopak|Telinga|Baut pelipis) .*|Paruh)$/ },
    ...both((side, s) => {
      const parts = names => new RegExp(`^(${names}) ${side}$`);
      return {
        lengan: { parent: 'badan', at: [1.16 * s, 3.28, .42], parts: parts('Sendi bahu|Pelindung bahu|Lengan atas') },
        siku: { parent: `lengan ${side}`, at: s > 0 ? [1.52, 2.72, .72] : [-1.55, 2.78, .78], parts: parts(`Siku|Lengan bawah|Gelang|Telapak|Jempol${s > 0 ? '|Jari \\d' : ''}`) },
        paha: { parent: 'badan', at: [.6 * s, 1.95, 0], parts: parts('Pinggul|Paha|Betis') },
        kaki: { parent: `paha ${side}`, at: [.72 * s, .62, -.02], level: true, parts: parts('Gelang kaki|Tapak|(Jari|Cincin jari|Cakar jari) kaki \\d') },
        sayap: { parent: 'badan', at: [.82 * s, 3.5, -.92], parts: parts('Bulu .*|Bahu sayap|Engsel sayap') },
      };
    }),
    tongkat: { parent: 'siku kanan', at: [-1.72, 2.5, 1.72], level: true, parts: /^(Tongkat|Kepala tongkat|.* lentera( \d)?|Jari \d kanan)$/ },
  },
  poses: {
    raise: {
      kepala: [-8, -14, 0], 'lengan kanan': [-62, 0, 14], 'siku kanan': [-26, 0, 0], tongkat: [0, 0, 0],
      'lengan kiri': [10, 0, 14], 'sayap kiri': [0, 0, 16], 'sayap kanan': [0, 0, 16],
    },
    hover: {
      lift: 1.5, badan: [12, 0, 0], kepala: [-14, 0, 0], 'lengan kanan': [-30, 0, 20], tongkat: [10, 0, 8], 'lengan kiri': [-6, 0, 34],
      'paha kiri': [6, 0, 8], 'kaki kiri': [34, 0, 0], 'paha kanan': [-22, 0, 8], 'kaki kanan': [22, 0, 0], 'sayap kiri': [0, 0, 58], 'sayap kanan': [0, 0, 58],
    },
  },
};

const wing = {
  bones: {
    alas: { still: true, at: [0, 0, 0], parts: /^DisplayBase/ },
    pinggul: { at: [0, 3.55, 0], parts: /^(CrotchFlap|FrontSkirt|RearSkirt|SideSkirt|WaistCore)/ },
    dada: { parent: 'pinggul', at: [0, 3.9, 0], parts: /^(Abdomen|BackpackCore|Thruster|WingBinderBase|Chest|Neck)/ },
    kepala: { parent: 'dada', at: [0, 5.35, 0], parts: /^(Cheek|Chin|Crest|Eye|Face|FinBlock|HeadSide|Helmet|MouthLine|VFin)/ },
    ...both((side, s) => {
      const parts = names => new RegExp(`^(${names})${s > 0 ? 'L' : 'R'}( .*)?$`);
      return {
        lengan: { parent: 'dada', at: [1.25 * s, 5, 0], parts: parts('Shoulder\\w+|UpperArm') },
        siku: { parent: `lengan ${side}`, at: s > 0 ? [1.771, 4.27, .089] : [-1.808, 4.343, .263], parts: parts('ElbowJoint|Fist(Line)?|Forearm(Fin|Line)?') },
        paha: { parent: 'pinggul', at: [.62 * s, 3.35, 0], parts: parts('HipJoint|Thigh(Line)?') },
        lutut: { parent: `paha ${side}`, at: [.67 * s, 2.32, -.05], parts: parts('Knee(Armor|Joint)|LowerLeg|Shin(Line|Panel)|Boot\\w*|Sole') },
        'lengan sayap': { parent: 'dada', at: [.55 * s, 5.15, -1.1], parts: parts('WingArm\\w+') },
        sayap: { parent: `lengan sayap ${side}`, at: [2.1 * s, 7.8, -1.57], parts: parts('Wing (Boss|BossHole|Main|Second)') },
      };
    }),
    senapan: { parent: 'siku kanan', at: [-2.115, 3.823, 1.324], level: true, parts: /^TBR / },
  },
  poses: {
    shoot: {
      dada: [0, 22, 0], kepala: [0, -20, 0], 'lengan kanan': [-58, 0, 10], 'siku kanan': [-10, 0, 0], senapan: [-44.7, 24.7, 0],
      'lengan kiri': [16, 0, 16], 'siku kiri': [-20, 0, 0], 'sayap kiri': [0, 0, 14], 'sayap kanan': [0, 0, 14],
    },
    hover: {
      lift: 1.8, pinggul: [10, 0, 0], kepala: [-10, 0, 0], 'lengan kanan': [-10, 0, 20], 'lengan kiri': [8, 0, 28], 'siku kiri': [-14, 0, 0],
      'paha kanan': [-26, 0, 5], 'lutut kanan': [44, 0, 0], 'paha kiri': [10, 0, 6], 'lutut kiri': [22, 0, 0], 'sayap kiri': [0, 0, 48], 'sayap kanan': [0, 0, 48],
    },
  },
};

export const POSES = { stand: 'Berdiri', shoot: 'Menembak', raise: 'Angkat lentera', hover: 'Melayang', land: 'Mendarat' };
export const RIGS = { badak, burungHantu, wing };
