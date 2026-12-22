const descriptions = {
  beaker: 'Place a full beaker or empty it slowly into a second vessel. Sink 1 has a separate partial-pour goal.',
  mirror: 'Two adjusters steer the laser spot on a target card. The Newport table has its own optical path.',
  wafer: 'Move a 150 mm wafer with tweezers or a vacuum wand, or seat a loaded cassette.',
  squeeze: 'Deliver one drop with a bottle or pipette, or squeeze 25 mL from a wash bottle.',
  door: 'Release the latch and open the cabinet door. Instrument 011 also has a clamshell model.',
  lid: 'Lift the sealed clamshell lid and control its speed at the stop.',
  spin: 'Two mechanical goals cover the lid and keyed chuck. The coating workflow adds chip handling, a vacuum button and resist dosing.',
  fridge: 'Fasten the sample box on the dilution insert and connect its coaxial line.',
  lockin: 'Engage and release a BNC bayonet on the amplifier.',
  sma: 'Thread the connector onto the patch panel and tighten it with a torque wrench.',
  mla: 'Four control goals carry over. The rebuilt station adds loading, unloading and reseating a loose chip with tweezers.',
  etcher_2: 'Operate the chamber hood and lid, cycle the vacuum and focus the sample microscope.',
  sink_1: 'Four bench controls plus two liquid goals. Fill to the blue line with the DI nozzle, or pour between beakers leaving 100 ± 5 mL.',
  sink_2: 'Four bench controls plus DI filling, wet etching and development. The chip workflows use a pull cap, two dippers, a rinse, nitrogen drying and waste collection.',
  multi_hotplate: 'Two temperature goals. The original pickup used a sliding stage. The rebuilt pickup requires lifting and returning a chip with tweezers.',
  steel: 'Lift and return a chip using a loose pair of steel tweezers.',
  soft: 'Repeat the chip pickup with soft tips.',
  table: 'New photo-based Newport table with an OptiCool cryostat. Adjust the 532 nm beam at the camera and sample, or balance detector power.'
};
const names = {
  'beaker.place': 'Place a filled beaker', 'beaker.pour': 'Pour the full volume',
  'mirror.center': 'Center the laser spot', 'mirror.steer': 'Steer to the target',
  'wafer.tweezer_transfer': 'Transfer with tweezers', 'wafer.wand_transfer': 'Transfer with the vacuum wand',
  'wafer.cassette_load': 'Seat the loaded cassette',
  'squeeze.eyedrop_place': 'Dispense one drop from the bottle', 'squeeze.pipette_place': 'Dispense one drop from the pipette',
  'squeeze.wash_aim': 'Measure 25 mL from the wash bottle',
  'door.open': 'Unlatch and open the door', 'lid.open': 'Open the chamber lid',
  'spin.lid_open': 'Remove the lid', 'spin.chuck_mount': 'Seat the keyed chuck',
  'spin.coat': 'Spin-coat with 25 µL of resist at 3,000 rpm for 30 s',
  'mla.load': 'Load the chip for writing', 'mla.unload': 'Unload the chip', 'mla.recover': 'Reseat a loose chip',
  'mla.position': 'Move to the write position', 'mla.access': 'Open the loading bay',
  'mla.vacuum': 'Secure the chip under vacuum', 'mla.stop': 'Test the emergency stop',
  'etcher_2.open': 'Open the chamber', 'etcher_2.close': 'Close the chamber',
  'etcher_2.inspect': 'Focus and center the sample', 'etcher_2.pump': 'Cycle the vacuum',
  'sink_1.uncover': 'Uncover the bath', 'sink_2.open': 'Open the left waste funnel',
  'sink_1.partial_pour': 'Pour until 100 ± 5 mL remains',
  'sink_2.etch': 'Etch in 10% phosphoric acid for 60 s',
  'sink_2.develop': 'Develop in 1× solution for 60 s',
  'multi_hotplate.adjust': 'Set one hotplate', 'multi_hotplate.pair': 'Set two hotplates',
  'multi_hotplate.pickup': 'Lift and return the chip',
  'table.center': 'Center the beam at both planes', 'table.balance': 'Balance the two powers at 50:50'
};
for (const sink of ['sink_1','sink_2']) {
  names[sink + '.fill'] = 'Fill the beaker to the blue line';
  names[sink + '.swivel'] = 'Align the rinse spout';
  names[sink + '.water'] = 'Rinse the basin';
  names[sink + '.gas'] = 'Use the nitrogen nozzle';
}
