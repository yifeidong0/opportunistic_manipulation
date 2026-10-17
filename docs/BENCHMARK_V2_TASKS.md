# Benchmark v2: everyday scenes, everyday effectors (proposal + what is implemented)

Goal: tasks a person meets at home or in the office where the useful effector is an ordinary object that was not made
for the job — and sometimes a counterintuitive one (a coin as a screwdriver, a mug's handle as a hook, a butter knife
left wedged as a prop). Objects are modelled as rigid compound boxes with real-world dimensions (not restricted to
YCB; YCB / scanned meshes can replace them later). The planner still never reads object names: the same geometry
interface (faces, grooves, undersides, hooks) has to discover that a coin's edge fits a slot.

## Everyday object pool (`src/bdex/assets/everyday.py`, dimensions from common household items)
| Room | Object | Modelled geometry | What it can afford |
|---|---|---|---|
| kitchen | tablespoon | 15 cm handle + 4.5 × 3.2 cm bowl, 3 mm | bowl edge as a scoop/hook, handle as a probe |
| kitchen | dinner fork | 13 cm handle + 4 tines (2 mm) | tines as a hook / rake |
| kitchen | butter knife | 10 cm blade 1.8 cm × 2 mm, blunt | thin wedge, lever, slot driver |
| kitchen | wooden spoon | 25 cm handle 1.6 cm, bowl 6 × 4 cm × 8 mm | long probe, broad pusher |
| kitchen | chopstick | 23 cm × 7 mm | thin long probe |
| kitchen | mug | 8 cm cup (wall boxes) + ring handle | the handle as a hook (counterintuitive) |
| kitchen | cutting board | 30 × 20 × 1.5 cm | broad pusher, bridge |
| office | 30 cm ruler | 30 × 3 cm × 3 mm | long flat sweeper, wedge |
| office | credit card | 8.6 × 5.4 cm × 1 mm | very thin wedge |
| office | coin (2 €) | 2.6 cm × 2.2 mm | slot driver (counterintuitive) |
| office | bent paper clip | 1 mm wire, 8 cm, hooked end | thin hook |
| office | pencil | 18 cm × 7 mm | probe |
| living room | wire coat hanger | 40 cm × 3 mm wire with hook | long thin hook |
| living room | TV remote (as a tool) | 17 × 4.5 × 2 cm | blunt pusher |
| living room | key | 6 cm, 2 mm blade | slot driver, small hook |

## Proposed tasks (★ = implemented in this round)
1. ★ **CouchRemoteRetrieve** (living room). The TV remote slid under a sofa (clearance 4–5.5 cm), behind a sofa leg.
   Stage 1: sweep it sideways out of the leg's shadow (a long flat object: ruler, wooden spoon); stage 2: reach over it
   and drag it out (needs a hook-like end that fits under the sofa: coat hanger, fork tines, spoon bowl).
2. ★ **CoinTwistLock** (office/living room). A battery cover locked by a slotted quarter-turn knob (a separate body;
   its tab sits in a notch of the cover). Stage 1: turn the knob 90° (a coin or key edge fits the 2.5 mm slot;
   a screwdriver is not available); stage 2: slide the cover out along its rails (push its grip ridge).
3. ★ **PropAndStand** (kitchen, multi-object). A cutting board lies flush in a tray. Stage 1: lift its edge with a thin
   wedge (butter knife / credit card); stage 2: *leave the wedge under the edge as a prop* and release it (the board
   stays lifted); stage 3: with a different object, push the board up until it rests against the backsplash. Without
   the prop the lifted board falls back, so the second effector could never be brought in (cf. EdgeLiftAndSeat).
4. **MugHandleHook** (kitchen). A tea strainer's ring hangs on a hook behind the faucet: hook it with a mug's handle,
   lift it off, place it on the counter. (Needs ring/handle geometry and lifting; designed, not implemented.)
5. **ShelfBookTilt** (office). A book pushed flush between others: press a ruler on its top back edge to tilt it out,
   then pull it with a paper clip hooked over the spine. (Rotational 3D contact; designed.)
6. **DrawerUnderDesk** (office, multi-object). A coin rolled under a drawer cabinet: lift the cabinet edge with a
   wedge (book corner), slide a ruler under, rake the coin out with the ruler. (Designed.)
7. **JarLidLever** (kitchen). Break a jar lid's vacuum by levering the lid edge with a spoon tip, then turn it with a
   rubber-gripped object. (Needs friction-rich contacts; designed.)

Counterintuitive uses covered by the implemented tasks: coin/key as screwdriver (2), spoon bowl / fork tines as a drag
hook (1), a tool left behind as a fixture (3).
