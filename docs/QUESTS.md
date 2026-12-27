# Wheels & Bones — all quests

Generated from `game.py` by `python docs/export_quests.py` — do not edit by hand.

Found a mistake? Note the quest number and step, what is wrong and how it should be (or use the ⚑ flag in the game — it attaches a screenshot).

## Workshop jobs

### 1. Rear wheel puncture
- **Client:** Martin (you)  
- **Wheelchair:** Invacare 9000 (standard folding)  
- **Symptom:** The rear wheel is flat: the chair pulls to one side and rolls heavily. And it's a long way to the party.

**Inspection clues (what the player sees)**

- *Tire* — The tire is soft; there's a mark from something sharp on the side.
- *Inner tube* — The inner tube is completely flat.
- *Valve* — The valve is intact, but there's no air.
- *Rim* — The rim is true, no dents.
- *Wheel lock* — The wheel lock is fine — it has nothing to do with this.
- *Spokes* — The spokes are molded: intact, no cracks.

**Diagnosis options**

- ✅ (correct) Punctured inner tube: the rear wheel is flat
- ❌ Bent rim: the wheel wobbles and bumps — The rim is true. Rims rarely bend, and only from a hard impact.
- ❌ Loose wheel lock dragging on the wheel — The wheel lock doesn't cause a flat tire.

**Repair steps**

1. Let the remaining air out completely through the valve.  
   *Tool:* Hands and eyes → *Part:* Valve  
   *Hint:* Barty: “The master always let the spirit out of the wheel first. Solemnly.”  
   *After the step:* With the tube deflated, the tire comes off easily.
2. Slide a tire lever between the rim and the tire, lever the bead over the rim, and hold the lever in place.  
   *Tool:* Tire lever → *Part:* Tire (also accepted: Rim)  
   *Hint:* Barty: “He did it with two shoehorns! ...or not.”  
   *After the step:* Tire levers are plastic — hold them at the end; they break easily.  
   *If wrong:* The tire bead is pried up with a tire lever, between the rim and the tire.
3. Run a second tire lever around the wheel — take one bead off the rim.  
   *Tool:* Tire lever → *Part:* Tire  
   *After the step:* Remove only one bead; leave the other on the rim.
4. Pull the tube out of the tire.  
   *Tool:* Hands and eyes → *Part:* Inner tube  
   *After the step:* Carefully, so you don't snag the valve.
5. Run a finger inside the tire and along the rim — remove glass/splinters.  
   *Tool:* Hands and eyes → *Part:* Tire (also accepted: Rim)  
   *Hint:* Barty: “Oh, I remember this — he once found a coin in here. Moneybags.”  
   *After the step:* Miss a shard and the new tube will puncture right away.
6. Pump a little air into the new tube through the valve so it keeps its round shape.  
   *Tool:* Pump → *Part:* Inner tube (also accepted: Valve)  
   *After the step:* A half-inflated tube sits in the tire more easily and evenly.
7. Guide the valve through the hole in the rim.  
   *Tool:* Hands and eyes → *Part:* Valve (also accepted: Rim)
8. Lay the tube into the tire all the way around.  
   *Tool:* Hands and eyes → *Part:* Inner tube (also accepted: Tire)  
   *After the step:* The tube should sit evenly, with no twists.
9. Tuck the tire bead in by hand, working around from the valve.  
   *Tool:* Hands and eyes → *Part:* Tire  
   *After the step:* Push the last section on with your palms; a tire lever is a last resort here — it easily pinches the tube.
10. Check that the valve stands straight, not at an angle.  
   *Tool:* Hands and eyes → *Part:* Valve  
   *After the step:* A crooked valve will chafe through over time.
11. Attach the pump to the valve and inflate to the pressure printed on the tire sidewall.  
   *Tool:* Pump → *Part:* Tire (also accepted: Valve)  
   *Mini-game:* pump  
   *Hint:* Barty: “Pump until it rings! ...not until it bursts, of course.”  
   *After the step:* Correct pressure reduces rolling resistance and strain on the shoulders.

**Test:** You spin the wheel — it holds air and rolls smoothly and easily.  
**What you learn:** The recommended pressure is printed on the tire sidewall. Low pressure = harder pushing and more strain on the shoulders (injury risk). Check pressure once a week.  
**Client says:** Martin: “I... fixed a wheelchair? Hey, this is actually kind of addictive.”  

---

### 2. Caster flutter — Variant 1/2
- **Client:** Aelin the Elf  
- **Wheelchair:** Progeo Ego (active, rigid frame)  
- **Symptom:** At speed the front wheel starts to shake rapidly and the chair veers to one side.

**Inspection clues (what the player sees)**

- *Caster (front)* — The front wheel wobbles; long hair is wound around the axle (elven!).
- *Caster stem* — The caster stem wobbles in its housing — there's play. The fork mounting itself is tight.
- *Tire* — The rear tire is properly inflated.
- *Wheel lock* — The wheel lock holds.
- *Bearing* — The rear bearing is quiet.

**Diagnosis options**

- ✅ (correct) Caster stem play and hair in the axle
- ❌ Loose caster fork mounting bolts — The fork is firmly seated — it's the stem itself that has play.
- ❌ Flat rear tire — the chair pulls to one side — The tire is fine. The shaking comes from the front.

**Repair steps**

1. Remove the caster wheel from the fork (hint: the bolt has a six-sided hole in its head).  
   *Tool:* Hex key (Allen wrench) → *Part:* Caster (front)  
   *After the step:* It's usually held by a single bolt.
2. Clean hair and dirt out of the caster axle with tweezers/brush.  
   *Tool:* Brush/tweezers → *Part:* Caster (front)  
   *Hint:* Barty: “So much hair — as if someone's been shedding for centuries. Ah yes, that's me.”  
   *After the step:* Wound-up hair is a common reason a caster won't spin freely.
3. Spin the caster wheel by hand: does it turn freely without wobbling?  
   *Tool:* Hands and eyes → *Part:* Caster (front)  
   *After the step:* If it wobbles, the tread is worn or it won't spin freely, the wheel needs replacing.
4. Tighten the caster stem bearing assembly until there's slight friction (hint: a hex-shaped nut is holding it in place).  
   *Tool:* Crescent wrench → *Part:* Caster stem  
   *Hint:* Barty: “Tighter! Even tighter! ...actually no, he cursed later when it seized.”  
   *After the step:* A little more friction in the stem damps flutter.  
   *If wrong:* The caster stem assembly is tightened with a socket or crescent wrench.
5. Bolt the caster wheel back onto the fork (hint: the bolt has a six-sided hole in its head).  
   *Tool:* Hex key (Allen wrench) → *Part:* Caster (front)  
   *After the step:* Overtighten the mount and the wheel will bind.
6. Spin and rock the caster: it turns freely with no play.  
   *Tool:* Hands and eyes → *Part:* Caster (front) (also accepted: Caster stem)  
   *After the step:* Spins freely with no play — the bolt is tightened just right.

**Test:** A run across the workshop — no flutter, the chair tracks straight.  
**What you learn:** Three causes of caster flutter: high speed, stem play and misalignment. A little friction in the stem bearing stops the shaking; clean hair from the axle regularly.  
**Client says:** Aelin: “Now it glides silently, like an elven boat. My thanks!”  

---

### 2. Caster flutter — Variant 2/2
- **Client:** Aelin the Elf  
- **Wheelchair:** Progeo Ego (active, rigid frame)  
- **Symptom:** At speed the front wheel starts to shake rapidly and the chair veers to one side.

**Inspection clues (what the player sees)**

- *Caster (front)* — The wheel is intact, the axle is clean and it spins freely — but the whole fork wobbles about.
- *Caster stem* — The stem has no play — it's the fork mounting itself that's loose.
- *Frame bolts/nuts* — The caster fork mounting bolts are noticeably loose.
- *Tire* — The rear tire is fine.
- *Bearing* — The bearings are quiet.

**Diagnosis options**

- ✅ (correct) Loose caster fork mounting bolts
- ❌ Caster stem play and hair in the axle — The stem is tight, the axle is clean — it's not them.
- ❌ Flat rear tire — the chair pulls to one side — The tire is fine. The shaking comes from the front.

**Repair steps**

1. Rock the caster fork by hand — find the play.  
   *Tool:* Hands and eyes → *Part:* Caster (front) (also accepted: Caster stem)  
   *After the step:* The fork rocks on a sound stem — so it's the mounting.
2. Tighten the caster fork mounting bolts (hint: the bolts have a six-sided hole in their heads).  
   *Tool:* Hex key (Allen wrench) → *Part:* Frame bolts/nuts (also accepted: Caster (front), Caster stem)  
   *Hint:* Barty: “Tap it with a hammer, it'll seat itself!” — no. Only the hex key.  
   *After the step:* Use a hex key of exactly the right size: a stripped bolt has to be drilled out.
3. Roll the caster wheel to ensure it spins freely, has no play.  
   *Tool:* Hands and eyes → *Part:* Caster (front)  
   *After the step:* Too tight and it binds; too loose and it'll shake loose again.

**Test:** A run across the workshop — the front is solid, the shaking is gone.  
**What you learn:** Front-end shaking isn't always the stem or bearing: check the fork mounting first. Tighten bolts with a correctly sized hex key and don't overtighten.  
**Client says:** Aelin: “Good as new! And I was about to replace the whole wheel.”  

---

### 3. Wheel lock doesn't hold
- **Client:** Wolf the Werewolf  
- **Wheelchair:** Quickie 2 (lightweight folding)  
- **Symptom:** A heavy werewolf complains: his chair rolls down the hill even with the wheel lock on.

**Inspection clues (what the player sees)**

- *Tire* — The rear tire is a bit low — that's already suspicious.
- *Wheel lock* — The wheel lock shoe doesn't press the tire properly; the mount has shifted slightly.
- *Frame* — The frame is intact.
- *Frame bolts/nuts* — The wheel lock clamp bolts are slightly loose.
- *Rear wheel* — The wheel spins freely.

**Diagnosis options**

- ✅ (correct) Low tire pressure and a shifted wheel lock
- ❌ Worn wheel lock — replace the whole assembly — Simple causes first: pressure and mounting.
- ❌ Bent frame — the wheel sits crooked — The frame is fine.

**Repair steps**

1. Measure the tire pressure — a soft tire “pulls away” from the lock shoe.  
   *Tool:* Pressure gauge → *Part:* Tire (also accepted: Rear wheel)  
   *Hint:* Barty: “Go straight for the bolts!” ...nope — pressure first.  
   *After the step:* The #1 cause of “the lock won't hold” is low tire pressure.
2. Top up the tire through the valve to the correct pressure.  
   *Tool:* Pump → *Part:* Tire (also accepted: Rear wheel, Valve)
3. Tighten the lock mechanism bolts; no luck? Loosen the two clamp bolts holding the lock to the frame (hint: six-sided hole in the head).  
   *Tool:* Hex key (Allen wrench) → *Part:* Wheel lock (also accepted: Frame bolts/nuts)  
   *After the step:* Don't overdo the mechanism bolts: overtighten them and the lock gets stiff to engage. With the clamp loosened, you can slide the whole assembly.
4. Slide the wheel lock toward the tire: 3–6 mm gap between lock shoe and tire when released.  
   *Tool:* Hands and eyes → *Part:* Wheel lock  
   *Mini-game:* gap  
   *After the step:* That's 1/8–1/4 inch — the usual working gap. Set it while the clamp is loose.
5. Tighten the clamp bolts, evenly alternating between them (hint: the bolts have a six-sided hole in their head).  
   *Tool:* Hex key (Allen wrench) → *Part:* Wheel lock (also accepted: Frame bolts/nuts)  
   *After the step:* Even tightening keeps the assembly straight.
6. Engage the wheel lock: the lock shoe presses firmly into the tire.  
   *Tool:* Hands and eyes → *Part:* Wheel lock  
   *After the step:* The engaged lock shoe holds the wheel — the chair won't roll away. Per the Quickie 2 manual, the shoe must embed in the tire at least 1/8 inch (3 mm).
7. Release the wheel lock and spin the wheel: the lock shoe doesn't touch the tire.  
   *Tool:* Hands and eyes → *Part:* Tire (also accepted: Wheel lock, Rear wheel)  
   *After the step:* The released lock shoe doesn't rub — the wheel spins freely.

**Test:** Wolf engages the lock and leans in with all his weight — the wheel doesn't budge. It holds!  
**What you learn:** “The wheel lock won't hold” is most often fixed with tire pressure and tightening/shifting the mount. Use a hex key (Allen wrench) of EXACTLY the right size: a stripped bolt has to be drilled out.  
**Client says:** Wolf: “Ah-woooo! Rock solid. Bring on the full moon and the hill!”  

---

### 4. Rattle: loose spokes
- **Client:** Tilly the Fairy  
- **Wheelchair:** Progeo Exelle Junior (pediatric)  
- **Symptom:** Something rattles while rolling and the rear wheel wobbles a bit — the tiny fairy is worried.

**Inspection clues (what the player sees)**

- *Spokes* — Three spokes feel softer than their neighbors — they've come loose.
- *Rim* — The rim wobbles by 2–3 mm — a slight wobble out of true.
- *Frame bolts/nuts* — A few bolts on the frame have worked loose.
- *Bearing* — The bearing is quiet — it's a rattle, not a whine.
- *Inner tube* — The inner tube holds pressure.

**Diagnosis options**

- ✅ (correct) Loose spokes on the rear wheel
- ❌ Worn axle bearing — the wheel wobbles — A bearing whines or knocks; this is a rattle.
- ❌ Flat inner tube — the tire squashes as it rolls — The inner tube is fine.

**Repair steps**

1. Ping test: run a pencil across the spokes while turning the wheel.  
   *Tool:* Pencil → *Part:* Spokes  
   *Mini-game:* ping  
   *Hint:* Barty: “How musical! He used to play whole tunes this way. Bad ones.”  
   *After the step:* A clear “ping” = fine, a dull sound = a loose spoke.
2. Squeeze neighboring spokes in pairs — confirm by feel the ones that sounded dull.  
   *Tool:* Hands and eyes → *Part:* Spokes
3. With the spoke wrench, tighten the nipples of the spokes that sounded dull — a quarter turn each.  
   *Tool:* Spoke wrench → *Part:* Spokes (also accepted: Rim)  
   *Hint:* Barty: “Crank it hard, half a turn at a time... fine, little by little.”  
   *After the step:* Once, a quarter turn each, evenly: overtighten and the rim goes out of true. Exact tensioning is done on a truing stand.
4. Tighten the loose bolts/nuts on the frame (hint: the bolts have a six-sided hole in their head).  
   *Tool:* Hex key (Allen wrench) → *Part:* Frame bolts/nuts  
   *After the step:* A stripped bolt is replaced with one of the same strength grade (number on the head).

**Test:** You roll the wheel — the rattle is gone and the rim runs true.  
**What you learn:** Spoke tension is checked with a ping test. Tighten to the right tension and evenly — overtighten and the rim goes out of true. Loose frame fasteners get tightened before everything else starts rattling.  
**Client says:** Tilly: “So quiet! Now you can hear me buzz. Thank you!”  

---

### 5. Whine at the rear wheel — Variant 1/2
- **Client:** Gra the Orc  
- **Wheelchair:** Progeo Noir 2.0 (rigid frame)  
- **Symptom:** Rolling makes a whine and a rustle; the rear wheel turns stiffly and stops quickly.

**Inspection clues (what the player sees)**

- *Bearing* — The bearing hums and sticks slightly when turning.
- *Axle (QR)* — Dirt and hair are wound around the axle.
- *Rear wheel* — The wheel barely spins and stops right away.
- *Wheel lock* — The wheel lock is released and not rubbing.
- *Tire* — The tire is inflated.

**Diagnosis options**

- ✅ (correct) Axle bearing dirty/worn
- ❌ Wheel lock rubs the tire — The lock is released. The sound comes from the hub.
- ❌ Flat tire — the wheel rolls stiffly and drags — The tire is fine.

**Repair steps**

1. Remove the rear wheel: press the quick-release axle button and pull.  
   *Tool:* Hands and eyes → *Part:* Axle (QR) (also accepted: Rear wheel)  
   *After the step:* Quick-release: the button at the end of the axle frees the wheel.
2. Clean hair/dirt out of the axle and bearing with tweezers/a brush.  
   *Tool:* Brush/tweezers → *Part:* Bearing (also accepted: Axle (QR))  
   *Hint:* Barty: “With an orc, in there... don't ask. Just clean.”  
   *After the step:* Hair on the axle is a common cause of whining and stiff rolling.
3. Spin the bearing between your fingers: knocking/whining/sticking = replace it.  
   *Tool:* Hands and eyes → *Part:* Bearing  
   *After the step:* Noise is the first sign of a dying bearing.
4. Replace the bearing: drive the old one out of the hub and press in a new one, using a socket that matches the bearing's diameter as a driver.  
   *Tool:* Socket wrench → *Part:* Bearing  
   *After the step:* A worn bearing can't be fixed, only replaced. A bearing puller is even better; press only on the outer ring.
5. Lightly lubricate the axle.  
   *Tool:* Lubricant → *Part:* Axle (QR)  
   *Hint:* Barty: “Douse everything in oil!” — no, lubricant only where it's needed.  
   *After the step:* Do NOT pressure-wash the wheelchair — it blasts grease out of sealed bearings and rust follows.
6. Refit the wheel: press the axle button and push the axle fully home.  
   *Tool:* Hands and eyes → *Part:* Axle (QR) (also accepted: Rear wheel)  
   *After the step:* Let go of the button — the axle's locking balls must pop out and lock the wheel.
7. Pull the wheel away from the frame to ensure the axle is locked and the wheel doesn't come off.  
   *Tool:* Hands and eyes → *Part:* Rear wheel (also accepted: Axle (QR))  
   *After the step:* A quick-release axle that hasn't clicked home can let the wheel come off while riding.

**Test:** The wheel spins up and turns long and quietly. The orc is pleased.  
**What you learn:** The first sign of a dying bearing is noise (whine/knock/grinding); it's replaced as a whole. Pressure washing kills sealed bearings: water blasts the grease out.  
**Client says:** Gra: “QUIET. GOOD. Gra likes quiet.”  

---

### 5. Whine at the rear wheel — Variant 2/2
- **Client:** Gra the Orc  
- **Wheelchair:** Progeo Noir 2.0 (rigid frame)  
- **Symptom:** Rolling makes a whine and a rustle; the rear wheel turns stiffly and stops quickly.

**Inspection clues (what the player sees)**

- *Bearing* — The bearing turns smoothly and quietly — not the culprit.
- *Axle (QR)* — The axle is clean.
- *Rear wheel* — The wheel drags on one side — the side with the lock.
- *Wheel lock* — The lock shoe sits right against the tire and catches it even when released.
- *Tire* — The tire is inflated, but there's a wear stripe on the side — something was rubbing.

**Diagnosis options**

- ✅ (correct) Wheel lock slipped and rubs the tire
- ❌ Axle bearing dirty/worn — The bearing is quiet and smooth. The sound is outside, by the tire.
- ❌ Flat tire — the wheel rolls stiffly and drags — The tire is inflated.

**Repair steps**

1. Loosen the two wheel lock clamp bolts (hint: the bolts have a six-sided hole in their head).  
   *Tool:* Hex key (Allen wrench) → *Part:* Wheel lock  
   *After the step:* The clamp lets you slide the whole unit along the frame.
2. Slide the wheel lock away from the tire: 3–6 mm gap between lock shoe and tire when released.  
   *Tool:* Hands and eyes → *Part:* Wheel lock  
   *Mini-game:* gap  
   *Hint:* Barty: “Why not just remove the lock entirely?” — and roll downhill without one? No.  
   *After the step:* Working gap is 3–6 mm: no rubbing, but it grips when engaged. Set it while the clamp is loose.
3. Tighten the wheel lock clamp bolts, alternating between them (hint: the bolts have a six-sided hole in their head).  
   *Tool:* Hex key (Allen wrench) → *Part:* Wheel lock  
   *After the step:* Even tightening keeps the assembly straight.
4. Release the wheel lock and spin the wheel: the lock shoe doesn't touch the tire.  
   *Tool:* Hands and eyes → *Part:* Tire (also accepted: Wheel lock, Rear wheel)  
   *After the step:* The wheel spins for a long time without a scrape.
5. Engage the wheel lock: the lock shoe presses firmly into the tire.  
   *Tool:* Hands and eyes → *Part:* Wheel lock  
   *After the step:* The engaged lock holds — the wheel doesn't turn.

**Test:** The wheel spins long and freely; the lock grips only when asked.  
**What you learn:** “Whines and drags” isn't always the bearing: first check whether the wheel lock rubs. Working lock shoe gap is 3–6 mm; a rubbing lock eats the tire and the user's arm strength.  
**Client says:** Gra: “QUIET. ROLLS. Gra was wrong about the bearing. Gra is glad.”  

---

### 6. Leaking air cushion
- **Client:** Bomm the Troll  
- **Wheelchair:** Invacare 9000 XDT (heavy-duty, up to 159 kg)  
- **Symptom:** The cushion deflates; the troll “bottoms out” all the way to the seat base.

**Inspection clues (what the player sees)**

- *Cushion* — The air cushion (ROHO-type) slowly deflates — there's a puncture somewhere.
- *Seat* — The seat sling is fine.
- *Frame* — The frame is intact.
- *Valve* — The cushion valve holds — it's not leaking.

**Diagnosis options**

- ✅ (correct) Air cushion puncture
- ❌ The seat sling under the cushion sags — The sling is fine; the sinking is from the deflated cushion.
- ❌ Loose backrest — the troll slumps — Bomm sinks down to the seat base, not backwards — and on inspection the cushion was losing air.

**Repair steps**

1. Overinflate the cushion through its valve — pump it harder than usual, then close the valve.  
   *Tool:* Pump → *Part:* Cushion (also accepted: Valve)  
   *After the step:* An overinflated cushion is easier to check for punctures.
2. Submerge the cushion in a bowl of water and find the puncture by the bubbles.  
   *Tool:* Bowl of water → *Part:* Cushion  
   *Hint:* Barty: “Drown it! ...in a good way, for diagnosis.”  
   *After the step:* Bubbles show the exact spot of the leak.
3. Mark the puncture location.  
   *Tool:* Pencil → *Part:* Cushion  
   *After the step:* With a mark, you won't lose the puncture while the cushion dries.
4. Dry and degrease the patch area with a cloth.  
   *Tool:* Cloth → *Part:* Cushion  
   *After the step:* A patch only sticks to a clean, dry surface.
5. Apply a patch from the patch kit and press it down.  
   *Tool:* Patch → *Part:* Cushion  
   *After the step:* A ROHO kit always includes a patch.
6. Inflate the cushion through the valve until it starts to arch upward slightly, then close the valve.  
   *Tool:* Pump → *Part:* Cushion (also accepted: Valve)  
   *After the step:* ROHO instructions: inflate with extra air first; fine-tune with the person sitting on the cushion.
7. Bomm sits down. With his permission, slide your hand under his lowest pelvic bone.  
   *Tool:* Hands and eyes → *Part:* Cushion  
   *After the step:* ROHO hand check: your hand between the cushion and the pelvis tells you how much air is left.
8. Let air out through the valve until your fingertips under the pelvis can just move, then close the valve.  
   *Tool:* Hands and eyes → *Part:* Valve (also accepted: Cushion)  
   *Hint:* Barty: “Pump till it rings!” — no, here it's the opposite: overinflating is harmful.  
   *After the step:* 1.5–2.5 cm of air under the lowest pelvic bone (~1 finger). Bottoming out risks pressure sores; an overinflated cushion is like sitting on a rock.

**Test:** The troll sits down — the cushion holds and doesn't bottom out.  
**What you learn:** A properly inflated pressure-relief cushion prevents pressure sores: keep a ~1 finger gap under the pelvic bones. Find punctures by bubbles in water and patch them.  
**Client says:** Bomm: “Soft! Bomm sit. Bomm not fall. Bomm friend.”  

---

### 7. Seat elevator won't lower — Variant 1/2
- **Client:** Zix the Goblin Mechanic  
- **Wheelchair:** Quantum Edge 4 (mid-wheel drive, power seat elevator)  
- **Symptom:** Zix raised the seat to grab a jar of nuts from the top shelf — and now it won't come down. Joystick back — and it won't lower. “I only improved it a tiny bit! Well, maybe not tiny. Now I crawl at a quarter speed and can't get over the workshop threshold!”

**Inspection clues (what the player sees)**

- *Seat elevator* — The scissor mechanism is extended — the seat sits at the top. The mechanism is clean, nothing stuck.
- *Seat lift actuator* — The actuator housing is intact. But its connector at the electronics block is pulled out half a finger's width — the latch won't hold.
- *Connectors/wiring* — The lift harness is zip-tied to a home-made cup holder: with the seat raised it's stretched like a string and pinched by the frame at the bend. The sheathing is still intact.
- *Joystick (control box)* — The seat screen opens, lift mode can be selected, no error codes. The indicator is YELLOW with the iLevel icon next to it: seat raised, speed reduced.
- *Battery* — The charge indicator is full — Zix charged it all night.
- *Flip-up armrest* — On the armrest is a brand-new “Zix-Turbo” cup holder, bolted on tight.

**Diagnosis options**

- ✅ (correct) The harness stretched at the top and pulled out the actuator connector
- ❌ The controller locked the seat because of its position — A lockout is a RED indicator. Yellow only means the seat is raised and speed is reduced.
- ❌ Battery is low — not enough power for the lift — Charge is full, and if drained the Q-Logic 3 would show error 20 “Undervoltage”.

**Repair steps**

1. Put the wheelchair on the level floor of the workshop: nothing above the seat, clear space next to the scissor mechanism.  
   *Tool:* Hands and eyes → *Part:* Seat elevator  
   *After the step:* Edge 4 manual: move the seat only on a level surface, never under a table or shelf.
2. Turn on the power chair, press key 2 to open the seat screen, select “lift” and pull the joystick back.  
   *Tool:* Hands and eyes → *Part:* Joystick (control box) (also accepted: Seat elevator)  
   *After the step:* Joystick: forward is up, back is down. The seat stays at the top — now read the controller: is it a lockout or a break?
3. Check the indicator on the controller against the table in the Q-Logic 3 manual.  
   *Tool:* Hands and eyes → *Part:* Joystick (control box)  
   *Mini-game:* meter  
   *After the step:* The indicator and codes are the first thing you check before digging into the wiring.
4. Power down: turn off the joystick, take off the rear cover (two yellow clips) and press the yellow circuit breaker button.  
   *Tool:* Hands and eyes → *Part:* Battery (also accepted: Joystick (control box))  
   *After the step:* Connectors are only touched with the chair powered down: switch off the joystick first, then the breaker. The cover comes off without tools; the circuit breaker on the Edge 4 doubles as the battery disconnect.
5. Inspect the extended lift scissor mechanism from the outside, with a flashlight. Keep hands out of the mechanism.  
   *Tool:* Hands and eyes → *Part:* Seat elevator  
   *Hint:* Barty: “Stick your paw between the scissors and push — the seat will fold on its own!” — no! That's a pinch point: you don't put your hands in the mechanism even on a switched-off wheelchair.  
   *After the step:* The lift scissors are pinch points, even when still. Look with your eyes, not your fingers.
6. Inspect the actuator connector — housing intact, contacts free of green corrosion — and push it in until the latch clicks.  
   *Tool:* Hands and eyes → *Part:* Seat lift actuator (also accepted: Connectors/wiring)  
   *After the step:* The latch clicked — vibration won't pull it out. Cracked or scorched — we don't repair it; it goes to a certified technician.
7. Lift wiring: remove the cup-holder zip ties and route the harness to the factory mounting points, with slack for the lift.  
   *Tool:* Hands and eyes → *Part:* Connectors/wiring  
   *After the step:* The lift travels 30 cm up and down: the harness needs free play over the full height. Chafed sheathing isn't taped up — it's replaced by the service center.
8. Flip the circuit breaker lever down and put the rear cover back, closing both yellow clips.  
   *Tool:* Hands and eyes → *Part:* Battery  
   *After the step:* Lever down — the batteries are reconnected. Without the cover, dirt gets into the tray and fingers wander into the wiring.
9. Turn on the power chair, select “lift” with key 2 and pull the joystick back: the seat lowers.  
   *Tool:* Hands and eyes → *Part:* Joystick (control box) (also accepted: Seat elevator)  
   *After the step:* The command reaches the actuator: seat down, yellow is off, the iLevel icon is gone — green, full speed again, you can go outside and over the threshold.
10. Raise the seat fully with the joystick and lower it again, making sure the harness doesn't stretch at the top.  
   *Tool:* Hands and eyes → *Part:* Seat elevator (also accepted: Joystick (control box), Connectors/wiring)  
   *After the step:* We check the full travel: at the top the harness must lie loose, or it will happen again.

**Test:** The seat lowers smoothly, the yellow indicator goes out, Zix rolls over the threshold at full speed. He raises it again — at the top the harness lies loose.  
**What you learn:** A yellow indicator with the seat raised is normal: the wheelchair drives at a quarter speed. If the seat doesn't respond and the indicator isn't red, the command is getting lost on the way: the Edge 4 manual says to check that connectors are tight and the harness isn't pinched or stretched by the seat frame; a cracked connector or chafed harness is replaced only by the service center.  
**Client says:** Zix: “I'll keep the cup holder, but I won't touch the wires anymore. Almost. Thanks, bony!”  

---

### 7. Seat elevator won't lower — Variant 2/2
- **Client:** Zix the Goblin Mechanic  
- **Wheelchair:** Quantum Edge 4 (mid-wheel drive, power seat elevator)  
- **Symptom:** Zix raised the seat to grab a jar of nuts from the top shelf — and now it won't come down. Joystick back — and it won't lower. “I only improved it a tiny bit! Well, maybe not tiny. Now I crawl at a quarter speed and can't get over the workshop threshold!”

**Inspection clues (what the player sees)**

- *Seat elevator* — The lift scissors are extended, the seat is up. Between the seat frame and the base, right next to the scissors, a tin box “Zix-Box” is zip-tied on — full of nuts.
- *Seat* — Seat and backrest in the normal position, no tilt. Nut marks on the cushion.
- *Joystick (control box)* — The indicator is YELLOW with the iLevel icon; no codes. In lift mode, on the “down” command the seat jerks, the actuator hums and stops.
- *Seat lift actuator* — The actuator connector is seated tight, the cable intact.
- *Battery* — Charge is full.
- *Freewheel lever* — The freewheel levers are up — the motors are in drive mode.

**Diagnosis options**

- ✅ (correct) A foreign object got into the mechanism — the scissors have nowhere to fold
- ❌ The lift actuator burned out — the seat won't move — The actuator hums and moves the seat a finger's width: it's alive, something is just in the way.
- ❌ Motors in freewheel — the joystick won't send commands — The levers are up — the chair is in drive mode. And in freewheel the brakes are released, so the seat is never raised in it.

**Repair steps**

1. Check: the wheelchair is on a level floor, nothing above, the area around the scissors is clear.  
   *Tool:* Hands and eyes → *Part:* Seat elevator (also accepted: Seat)  
   *After the step:* The seat is about to move — it needs room.
2. Turn on the power chair, press key 2 to open the seat screen, select “lift” and pull the joystick back.  
   *Tool:* Hands and eyes → *Part:* Joystick (control box) (also accepted: Seat elevator)  
   *After the step:* The seat jerked and stopped, the actuator hums. Release the joystick — don't keep the motor under load.
3. Check the indicator on the controller against the table in the Q-Logic 3 manual.  
   *Tool:* Hands and eyes → *Part:* Joystick (control box)  
   *Mini-game:* meter  
   *After the step:* The indicator color tells a fault, a safety lockout and an obstruction apart.
4. Power down: turn off the joystick, take off the rear battery cover and press the yellow circuit breaker button.  
   *Tool:* Hands and eyes → *Part:* Battery (also accepted: Joystick (control box))  
   *After the step:* Work on the mechanism only with the wheelchair powered down: first the controller, then the breaker. Batteries disconnected — the actuator can't start while you're under the seat.
5. Inspect the scissor mechanism from the outside with a flashlight: what keeps them from folding?  
   *Tool:* Hands and eyes → *Part:* Seat elevator  
   *Hint:* Barty: “Let the seat squash the box once — it's heavy, it'll crush it!” — no! The scissors are pinch points: crushing anything with them is forbidden, you can break the actuator and the frame.  
   *After the step:* The “Zix-Box” sits exactly where the seat frame needs to come down.
6. Cut the zip ties, slide the box out sideways, hands clear of the scissors; check no nuts or ties remain.  
   *Tool:* Hands and eyes → *Part:* Seat elevator (also accepted: Seat)  
   *After the step:* Pull the box outward, not through the scissors. One nut in the scissor mechanism — and it all happens again.
7. Flip the circuit breaker lever down and put the cover back.  
   *Tool:* Hands and eyes → *Part:* Battery  
   *After the step:* Lever down — batteries connected.
8. Turn on the power chair, select “lift” with key 2 and pull the joystick back: the seat lowers all the way.  
   *Tool:* Hands and eyes → *Part:* Joystick (control box) (also accepted: Seat elevator)  
   *After the step:* The scissor mechanism has room to fold — the seat moves smoothly. Seat down: yellow is off, the iLevel icon is gone — green, full speed again.
9. Zix also asks for “siesta mode” with the seat raised. Check the TRU-Balance inhibit matrix.  
   *Tool:* Hands and eyes → *Part:* Joystick (control box)  
   *Mini-game:* meter  
   *After the step:* The matrix in the TRU-Balance 4 manual — what can't be combined with what.

**Test:** The seat glides down, the yellow indicator goes out, Zix rolls over the threshold at full speed. The box of nuts has moved to a shelf — the bottom one.  
**What you learn:** Before every seat movement the TRU-Balance manual says to check that nothing can get into the mechanism: the lift scissors are pinch points. If the seat is stuck and the indicator isn't red, don't force the joystick: power down and look for the obstruction. An elevated seat means quarter speed, and tilt or recline over 20° locks out elevating and driving.  
**Client says:** Zix: “So the Zix-Box and the lift don't get along. I'll move it to a shelf. The bottom one. Thanks, bony!”  

---

### 8. Jerky joystick, torn boot
- **Client:** Mora the Sorceress  
- **Wheelchair:** Permobil M3 Corpus (mid-wheel drive)  
- **Symptom:** The wheelchair veers and jerks when steering; the rubber boot at the joystick base is torn. Mora was recently caught in a downpour.

**Inspection clues (what the player sees)**

- *Joystick knob (stick)* — The joystick sticks a little and doesn't always return to center.
- *Joystick boot* — The rubber boot at the base is torn — moisture may have gotten inside.
- *Connectors/wiring* — The joystick cable connector is loose.
- *Joystick (control box)* — The joystick beeps now and then; the display shows a joystick error (not a motor one).
- *Battery* — Charge is fine.

**Diagnosis options**

- ✅ (correct) Joystick got wet and dirty, the boot is torn
- ❌ Burnt-out motor — the chair veers to one side — The display shows a joystick error, not a motor error, and the joystick sticks — that's what makes it veer.
- ❌ Low battery — the chair jerks — Charge is normal — see the battery inspection.

**Repair steps**

1. Turn the chair off with the button on the joystick.  
   *Tool:* Hands and eyes → *Part:* Joystick (control box)  
   *After the step:* Wet electronics aren't left powered: water + current = short circuit.
2. Blot the joystick with a dry cloth.  
   *Tool:* Cloth → *Part:* Joystick (control box) (also accepted: Joystick knob (stick))  
   *Hint:* Barty: “Switch it on right away — let's see if it's alive!” — no: wet electronics are dried first.  
   *After the step:* Now the chair dries somewhere warm until it is completely dry: a wet chair is never switched on.
3. Once it's dry, turn on the joystick and look at the display: what code is it showing?  
   *Tool:* Hands and eyes → *Part:* Joystick (control box)  
   *Hint:* Barty: “Turn it off and on again. The great magic of the 21st century, they say.”  
   *After the step:* A restart often “wakes up” the joystick, and the code tells you where to look: here it's the joystick, not a motor.
4. Switch the joystick off again — the rest is done with the chair off.  
   *Tool:* Hands and eyes → *Part:* Joystick (control box)  
   *After the step:* With the power on, a deflected joystick is a command to drive.
5. Push the joystick knob over and let go: it should spring back to center by itself.  
   *Tool:* Hands and eyes → *Part:* Joystick knob (stick)  
   *After the step:* The chair is off, so handling the knob is safe. A bent knob or a weak spring is a job for a technician.
6. Wipe dirt and dust off the joystick with a dry cloth.  
   *Tool:* Cloth → *Part:* Joystick knob (stick) (also accepted: Joystick boot, Joystick (control box))  
   *After the step:* Dirt at the base dulls the response.
7. Reseat the joystick cable connector while the power is off.  
   *Tool:* Hands and eyes → *Part:* Connectors/wiring  
   *After the step:* A loose cable connector is a common cause of jerking. Connectors are only touched with the chair switched off.
8. Replace the torn rubber joystick boot right away.  
   *Tool:* Hands and eyes → *Part:* Joystick boot  
   *Hint:* Barty: “Wrap it in tape!” — no, moisture will kill the board; it needs a new boot.  
   *After the step:* A torn boot lets moisture into the electronics — replace it right away, while the chair is off.
9. Turn on the joystick and push it gently: drive slowly and check the response.  
   *Tool:* Hands and eyes → *Part:* Joystick (control box) (also accepted: Joystick knob (stick))  
   *After the step:* New boot, tight connector — you can switch on. If it still jerks, a technician calibrates it with a service programmer — don't reprogram it yourself.

**Test:** The joystick snaps back to center, the wheelchair drives straight, the boot is intact and dry.  
**What you learn:** A wet wheelchair is dried first and only then switched on. A joystick is fixed by restarting, cleaning and checking the connector (with the chair off), while calibration is done by a technician with a programmer. A torn boot is replaced right away: moisture ruins electronics. Leave complex electronics to a certified technician.  
**Client says:** Mora: “And no magic at all — just hands. Impressive, dead man.”  

---

### 9. Stalled; motor whine and veering
- **Client:** Grund the Golem  
- **Wheelchair:** Drive Trident HD (bariatric, front-wheel drive)  
- **Symptom:** The golem's heavy wheelchair stalled in the middle of the workshop (the power died), and before that a motor was whining and pulling to one side.

**Inspection clues (what the player sees)**

- *Freewheel lever* — Each motor has a freewheel lever with a yellow tip. They're up now — the motors are in drive mode, so the chair can't be pushed by hand.
- *Motor* — One motor whines louder than the other.
- *Connectors/wiring* — One motor's connector is loose.
- *Battery* — The battery is completely drained.
- *Axle (QR)* — Debris is wound around the axle.
- *Joystick (control box)* — The joystick is dark — no power.
- *Frame* — The frame is intact.

**Diagnosis options**

- ✅ (correct) Freewheel and roll it out first, then find the cause
- ❌ Drag it with the motors engaged — it's quicker — It won't roll with the motors engaged; you could damage the drive.
- ❌ Replace the motor at once: it whined and pulled aside — Simple things first: connectors, debris in the wheels, noise.

**Repair steps**

1. Switch the power off with the joystick's power button, even if the screen is dark: the joystick may just be asleep while the chair is still on.  
   *Tool:* Hands and eyes → *Part:* Joystick (control box)  
   *Hint:* Barty: “Pull the levers while it's moving!” — absolutely not; turn off the power first.  
   *After the step:* Freewheel is engaged ONLY with the power off, otherwise the controller throws an error.
2. On level ground, lower both freewheel levers (yellow tips).  
   *Tool:* Hands and eyes → *Part:* Freewheel lever  
   *After the step:* Freewheel disengages the motors — and the brakes! Never do this on a slope.
3. Roll the wheelchair to the workbench, standing to its side.  
   *Tool:* Hands and eyes → *Part:* Frame  
   *After the step:* No brakes in freewheel; stay to the side, not in front or behind.
4. Clear debris and anything wound up from the wheels and axle.  
   *Tool:* Brush/tweezers → *Part:* Axle (QR)  
   *After the step:* Obstructions in the wheels cause jerking and veering.
5. Reseat the motor and sensor connectors (refresh the contact).  
   *Tool:* Hands and eyes → *Part:* Connectors/wiring  
   *After the step:* A loose motor connector interrupts the signal — hence the whine and veering.
6. Return the freewheel levers up (drive mode).  
   *Tool:* Hands and eyes → *Part:* Freewheel lever  
   *After the step:* Always return the motors to drive mode — otherwise the brakes don't work.
7. Charge the chair with a stock charger.  
   *Tool:* Charger → *Part:* Battery (also accepted: Joystick (control box))  
   *After the step:* The battery is completely drained — that's why it “died”.
8. After charging, turn on the joystick and push it gently: drive slowly — do both motors sound the same?  
   *Tool:* Hands and eyes → *Part:* Joystick (control box) (also accepted: Motor)  
   *After the step:* Levers in drive mode — you can switch on. Whine/knock = worn bearings or belt → see a certified technician.

**Test:** Battery charged, levers in drive mode, connectors tight. Grund drives a lap — the motors sound even, and the chair no longer pulls to the side.  
**What you learn:** Freewheel (yellow levers by the motors) lets you push the wheelchair by hand — only with the power OFF and on level ground, since the brakes are disengaged. Many “motor failures” are just loose connectors; motor and controller internals are a job for a technician.  
**Client says:** Grund: “GRUND. ROLLS. GRUND PLEASED.”  

---

### 10. Wheel lock doesn't hold on a slope
- **Client:** Yuki the Kitsune  
- **Wheelchair:** TiLite Aero Z (active, rigid frame)  
- **Symptom:** Yuki sets the chair on its locks by the coffee shop ramp, and it slowly creeps down: the left wheel slips under the lock.

**Inspection clues (what the player sees)**

- *Tire* — The left tire feels soft. The sidewall says 90–110 psi — clearly less.
- *Valve* — The valve is intact, cap in place. Air isn't leaking through it; the tire just hasn't been pumped in a while.
- *Rear wheel* — The wheel spins true and sits snugly on the axle.
- *Wheel lock* — In the locked position the lock shoe barely touches the left tire. On the frame tube there's a light mark: the clamp has slipped from its spot, away from the tire.
- *Frame bolts/nuts* — The two wheel-lock clamp bolts (3/16" hex) have worked loose.
- *Anti-tipper* — The anti-tippers are down and latched, the little wheels are intact. They have nothing to do with the lock.
- *Axle (QR)* — The quick-release axle is latched, the button is fully out, no play.
- *Spokes* — The spokes are evenly tensioned, the wheel doesn't wobble.

**Diagnosis options**

- ✅ (correct) Low tire pressure and the wheel-lock clamp slipped
- ❌ The lock is broken — replace the whole assembly — The lock is fine, it just shifted. Per the manual, pressure first, then clamp position.
- ❌ The quick-release axle is loose and the wheel slips — The axle is latched and has no play. The wheel turns because the lock isn't holding it.
- ❌ You need to pull the lock lever harder on descents — Locks are NOT brakes: you can't slow a moving chair with them. They only hold a parked one.

**Repair steps**

1. Check the pressure in both rear tires to ensure it matches the pressure printed on the tire's sidewall.  
   *Tool:* Pressure gauge → *Part:* Tire (also accepted: Valve)  
   *Hint:* Barty: “The Master used to say: it's not the lever that holds, it's the air. I didn't understand then. I still don't understand.”  
   *After the step:* TiLite: check pressure EVERY week. If the tire is low, the lock on that side may slip.
2. Inflate the tire through the valve to the pressure printed on the sidewall. Wheel locks are only adjusted on an inflated tire!  
   *Tool:* Pump → *Part:* Tire (also accepted: Valve)  
   *Mini-game:* pump  
   *Hint:* Barty: “Pump, pump... I'm counting out loud. One. Two. Uh... lots.”  
   *After the step:* If you set the lock on a flat tire, it will work wrong after you pump it up.
3. Loosen, but do NOT unscrew, the two wheel-lock clamp bolts (hint: the bolts have a six-sided hole in their head).  
   *Tool:* Hex key (Allen wrench) → *Part:* Wheel lock (also accepted: Frame bolts/nuts)  
   *Hint:* Barty: “Unscrew them completely so they don't get in the way!”  
   *After the step:* 3/16" hex key (≈4.8 mm). The bolts are loosened so the clamp can be slid along the frame.  
   *If wrong:* The clamp is loosened with a 3/16" hex key, and the bolts are not unscrewed all the way.
4. Slide the clamp toward the tire so the locked shoe presses into the tire by at least 5 mm (3/16").  
   *Tool:* Hands and eyes → *Part:* Wheel lock  
   *Mini-game:* gap  
   *After the step:* TiLite: the lock shoe must press into the tire by at least 3/16" (≈5 mm), otherwise the chair may roll.
5. Tighten both clamp bolts, one at a time (hint: the bolts have a six-sided hole in their head).  
   *Tool:* Hex key (Allen wrench) → *Part:* Wheel lock (also accepted: Frame bolts/nuts)  
   *After the step:* After any adjustment, all fasteners are tightened securely before riding.
6. Release the wheel lock.  
   *Tool:* Hands and eyes → *Part:* Wheel lock  
   *After the step:* The wheel-lock lever goes to the “released” position.
7. Spin the wheel: the lock shoe must not touch the tire.  
   *Tool:* Hands and eyes → *Part:* Rear wheel (also accepted: Spokes, Tire)  
   *After the step:* TiLite checklist: when released the lock doesn't touch the tire, hinges free of wear and play.
8. Engage both wheel locks.  
   *Tool:* Hands and eyes → *Part:* Wheel lock  
   *After the step:* The lock shoe is pressed into the tire — now the push test.
9. Push the wheelchair hard by the wheels: the wheels under the locks must not turn.  
   *Tool:* Hands and eyes → *Part:* Tire (also accepted: Wheel lock, Rear wheel)  
   *Hint:* Barty: “Great, now we can brake on the descent with these locks!” No! Wheel locks are not brakes.  
   *After the step:* The manual requires this test after every wheel lock adjustment.  
   *If wrong:* Simple check: push the chair by hand and watch the wheels.

**Test:** Yuki sets the wheelchair on its locks on the ramp and leans back: not a millimeter. Releases: the wheels spin freely and nothing rubs.  
**What you learn:** TiLite: an engaged wheel lock shoe presses into the tire at least 3/16" (≈5 mm). Adjust it only on a fully inflated tire (spec on the sidewall, check once a week). Wheel locks are not brakes, you must not slow a moving wheelchair with them, and the manual forbids slopes steeper than 10%.  
**Client says:** Yuki: “Three tails of thanks! Now I drink coffee instead of chasing the wheelchair.”  

---

### 11. Backrest skewed
- **Client:** Ivushka the Dryad  
- **Wheelchair:** Etac Cross 6 (folding, adjustable)  
- **Symptom:** Ivushka is pulled sideways all day: the backrest supports on one side and “buckles” on the other. By evening her back aches.

**Inspection clues (what the player sees)**

- *Backrest (posts, upholstery)* — The left backrest post is tilted back more than the right. The upholstery is stretched askew.
- *Frame bolts/nuts* — The 13 mm nut on the inner side of the left wheel mount is slightly loose. Marks are visible on the metal: the post has been rotating.
- *Cushion* — The cushion sits correctly: rounded corners between the backrest posts.
- *Tire* — Tires are inflated correctly: 110 psi (7.5 bar), as on the sidewall.
- *Wheel lock* — The wheel locks hold. The pin in the released position is 15–20 mm from the tire, which is normal.
- *Anti-tipper* — Anti-tippers are in place, the catch is snapped shut.

**Diagnosis options**

- ✅ (correct) The angle nut on one backrest post came loose
- ❌ The upholstery stretched: tightening the straps will do — The straps change the shape of the backrest, but not the angle of the posts. The skew is in the posts themselves.
- ❌ The client “sits wrong” — it's her posture — It's not about seating. Look at the posts: they're at different angles, no one could sit straight like that.

**Repair steps**

1. Engage both wheel locks with the chair on a level floor. Ivushka moves over to the bench.  
   *Tool:* Hands and eyes → *Part:* Wheel lock  
   *Hint:* Barty: “The master always said: first the wheel locks, then philosophy.”  
   *After the step:* We change the post angle on an empty wheelchair: it's safer, and the post moves freely.
2. Measure the distance from each backrest post to the armrest plate.  
   *Tool:* Tape measure → *Part:* Backrest (posts, upholstery)  
   *After the step:* This is exactly how Etac checks the backrest angle: the post ↔ armrest plate distance must match on both sides.
3. Loosen the 13 mm hexagonal nut on the inner side of the left wheel mount.  
   *Tool:* Crescent wrench → *Part:* Frame bolts/nuts  
   *Hint:* Barty: “Just turn every screw on the backrest one after another, one of them has to be the right one!”  
   *After the step:* This nut holds the backrest angle. The 4 and 8 mm bolts on the posts control the backrest HEIGHT, you don't touch them.  
   *If wrong:* The post angle is held by a 13 mm nut at the wheel mount — loosen it with the crescent or socket wrench.
4. Set the left post so the distance matches the right side.  
   *Tool:* Hands and eyes → *Part:* Backrest (posts, upholstery)  
   *Mini-game:* gap  
   *After the step:* Etac: the angle of both posts is the same.
5. Tighten the 13 mm hexagonal nut on the inner side of the left wheel mount.  
   *Tool:* Crescent wrench → *Part:* Frame bolts/nuts  
   *After the step:* The tightened nut won't let the post rotate again under weight.
6. Ivushka sits back down. Adjust the upholstery straps: the lower one first (pelvic support), then the upper, then the rest.  
   *Tool:* Hands and eyes → *Part:* Backrest (posts, upholstery)  
   *Hint:* Barty: “Tighten everything like a drum!” No: the backrest should follow the curve of the back.  
   *After the step:* Etac: the upholstery is adjusted with the person sitting in the wheelchair. Overtightened upper straps make the wheelchair fold worse.
7. Check the anti-tippers: lowered, catch snapped shut.  
   *Tool:* Hands and eyes → *Part:* Anti-tipper  
   *Hint:* Barty: “Take those little wheels off the back, they just get in the way!”  
   *After the step:* Etac: after ANY wheelchair adjustment, check that the anti-tippers work. If they don't work, the wheelchair can tip over.  
   *If wrong:* Anti-tippers aren't removed, they're checked by hand: lowered and snapped shut.

**Test:** Ivushka rides between the shelves: sits straight, the backrest supports equally on both sides, no more pull to the side.  
**What you learn:** Etac Cross 6: the backrest angle is set by a 13 mm nut on the inner side of the wheel mount, separately for each post. The manual requires setting both posts the same and checking the distance to the armrest plate. After any adjustment, check the anti-tippers.  
**Client says:** Ivushka (whispering): “Like the roots grew back straight. Thank you, master. Your book can come back with no late fee.”  

---

### 12. The tilt “clunks”, the wheelchair rocks backward
- **Client:** Iskra the Dragonling  
- **Wheelchair:** Zippie Iris (pediatric, tilt-in-space)  
- **Symptom:** When Iskra's chair is tilted back, it gives a dull “clunk” and seems to sag a little more. And on the carpet the wheelchair rocks backward and sideways.

**Inspection clues (what the player sees)**

- *Anti-tipper* — The left anti-tipper wheel is one hole higher than the right: to the floor about 62 mm on the left, about 45 mm on the right.
- *Tilt cable* — The right tilt trigger cable is slack, the trigger has noticeable free play.
- *Tilt lock (rocker/teeth)* — On the right, the plunger pin doesn't fully enter the rocker and barely catches.
- *Tilt trigger* — Both triggers are intact and spring back. The locking pin on the cord is in place.
- *Tire* — Tires 22": pressure 65 psi, as in the manual's table.
- *Wheel lock* — The locks engage and press into the tire more than 3 mm, which is normal.

**Diagnosis options**

- ✅ (correct) Anti-tippers at different heights, cable slack
- ❌ The whole tilt mechanism is broken, replace the frame — The mechanism is intact: the pin just doesn't reach because of the slack cable. This is an adjustment, not a replacement.
- ❌ The child fidgets too much in the seat — It's not the child: the wheelchair must be reliable under any movement. Look for the cause in the mechanics.
- ❌ Grease the cable with oil and it'll all go away — The Iris manual forbids lubricating the tilt mechanism. The slack is removed with the adjuster.

**Repair steps**

1. Engage both wheel locks with the chair on a level floor. Iskra moves into her mom's arms.  
   *Tool:* Hands and eyes → *Part:* Wheel lock  
   *Hint:* Barty: “Hi, little one! I'm a ghost, but a kind one. Almost not scary. Well, a little.”  
   *After the step:* On a level surface the measurements are honest. The lock should press into the tire at least 3 mm (1/8").
2. Measure the gap from the anti-tipper wheels to the floor on both sides.  
   *Tool:* Tape measure → *Part:* Anti-tipper  
   *After the step:* Iris spec: 38–51 mm (1½–2") in the lowered position.
3. Press the button on the left anti-tipper wheel and move it to the hole below.  
   *Tool:* Hands and eyes → *Part:* Anti-tipper  
   *Mini-game:* gap  
   *After the step:* Iris: both anti-tipper wheels must be at EXACTLY the same height.
4. Loosen the hexagonal locknut on the right tilt cable trigger adjuster.  
   *Tool:* Crescent wrench → *Part:* Tilt cable (also accepted: Tilt trigger)  
   *After the step:* The cable adjuster sits at the handle, next to the trigger.
5. Turn the cable adjuster until the slack is gone.  
   *Tool:* Hands and eyes → *Part:* Tilt cable (also accepted: Tilt trigger)  
   *Hint:* Barty: “Drip some oil on the cable, it'll tighten itself!”  
   *After the step:* Don't overtighten: the pin must extend and retract freely.  
   *If wrong:* The Iris tilt mechanism is not lubricated. The slack is taken up with the adjuster, by hand.
6. Squeeze and release the trigger while watching the plunger pin: squeezed — the pin is fully retracted; released — fully seated in the rocker.  
   *Tool:* Hands and eyes → *Part:* Tilt lock (rocker/teeth) (also accepted: Tilt trigger)  
   *After the step:* The main criterion for correct cable tension per the manual.
7. Tighten the hexagonal locknut on the right tilt cable trigger adjuster.  
   *Tool:* Crescent wrench → *Part:* Tilt cable (also accepted: Tilt trigger)  
   *After the step:* Otherwise the adjuster will unscrew from vibration and the cable will go slack again.
8. Squeeze both triggers and tilt the seat back.  
   *Tool:* Hands and eyes → *Part:* Tilt trigger  
   *Hint:* Barty: “Tilt it all the way, let the backrest lie flat, it's more fun!”  
   *After the step:* The mechanism only releases with both triggers. When a child is in the chair, their hands are on the armrests, feet on the footrest.  
   *If wrong:* The tilt is tested with both triggers and by hand. And never past the point where the backrest is parallel to the floor.
9. Release the triggers: the seat must lock solidly.  
   *Tool:* Hands and eyes → *Part:* Tilt lock (rocker/teeth) (also accepted: Tilt trigger)  
   *After the step:* When the triggers are released the rockers lock — the seat stays rock-solid.

**Test:** Iskra is back in the chair: the backward tilt is smooth, without a “clunk”, and the chair locks firmly in any position. On the carpet it no longer rocks: the anti-tippers are at the same height.  
**What you learn:** Zippie Iris: anti-tippers are set 38–51 mm (1½–2") from the floor, both sides strictly equal. The tilt cable is tensioned with the adjuster until the pin fully seats in the rocker, and the mechanism must not be lubricated. The weekly checklist covers cables, plunger and rocker; anti-tippers are inspected every three months. Slopes — no steeper than 6°.  
**Client says:** Iskra: “Hooray! Now I can lean back and watch the clouds like a real stargazer!”  

---

### 13. The tilt “creeps” and sticks
- **Client:** Granny Agatha  
- **Wheelchair:** Ki Mobility Focus CR (tilt-in-space)  
- **Symptom:** The grandson presses the trigger and the chair tilts in jerks. He releases the trigger and the seat still “creeps” back a little. Sometimes the trigger doesn't release the tilt at all.

**Inspection clues (what the player sees)**

- *Tilt cable* — Under the seat the tilt cable is pinched by a zip tie and bent almost at a right angle. There's a kink in the housing.
- *Tilt trigger* — The trigger moves stiffly and doesn't always return. The locking pin on its lanyard is in place.
- *Tilt lock (rocker/teeth)* — The teeth of the rotating frame are clean and intact, but the locking tooth doesn't sit fully into them.
- *Backrest gas spring* — The backrest gas springs hold their angle. They handle recline, not tilt.
- *Anti-tipper* — The anti-tippers are lowered and sit level.
- *Wheel lock* — The wheel locks clamp and hold.

**Diagnosis options**

- ✅ (correct) Kinked tilt cable: the locking tooth doesn't seat
- ❌ Tighten the adjuster harder and the kink is nothing to worry about — Ki Mobility: a cable with a kink or one that can't be adjusted is REPLACED. A kink isn't cured with the adjuster.
- ❌ The backrest gas springs are worn — the seat creeps — The gas springs recline the backrest, they don't tilt the seat. And they hold.
- ❌ Soak the cable in WD-40 so it moves smoother — The manual explicitly forbids WD-40 and petroleum solvents: they damage the components.

**Repair steps**

1. Engage the wheel locks with the chair on a level floor. Agatha moves to the armchair by the window.  
   *Tool:* Hands and eyes → *Part:* Wheel lock  
   *Hint:* Barty: “Madame Agatha! I'm the ghost of this workshop. Yes, the one and only. No, I did not drop your telescope in 1987.”  
   *After the step:* Ki asks for a level floor and engaged wheel locks when reclining the back. We do the same for the tilt cable.
2. Inspect the tilt cable along its whole length: kinks, sharp bends, incorrect routing.  
   *Tool:* Hands and eyes → *Part:* Tilt cable  
   *After the step:* Ki: cables are checked every week: operation, routing, bends and kinks.
3. Loosen the six-sided nuts holding the tilt cable fittings, remove the kinked cable, and install a new genuine Ki Mobility cable. Tighten the nuts again to secure it.  
   *Tool:* Crescent wrench → *Part:* Tilt cable  
   *Hint:* Barty: “Straighten it with pliers, it'll be as good as new!”  
   *After the step:* A cable with a kink or one that can't be adjusted is only replaced. Use only Ki-approved parts.  
   *If wrong:* A kink isn't straightened, the cable is replaced entirely.
4. Route the new cable along the standard path: smoothly, without sharp bends, and without pinching it with zip ties.  
   *Tool:* Hands and eyes → *Part:* Tilt cable  
   *After the step:* Ki: the cable should have as few bends as possible, that means less friction.
5. Loosen the six-sided locknut on the tilt cable adjuster (10 mm and 3/8" wrenches). Hold the adjuster body steady so it doesn't turn.  
   *Tool:* Crescent wrench → *Part:* Tilt cable (also accepted: Tilt trigger, Tilt lock (rocker/teeth))  
   *After the step:* You hold the adjuster body with one wrench and loosen the nut with the other.
6. Turn the threaded cable adjuster in or out until the slack is gone. The locking tooth must stay fully in the teeth.  
   *Tool:* Hands and eyes → *Part:* Tilt cable (also accepted: Tilt trigger, Tilt lock (rocker/teeth))  
   *After the step:* Rough adjustment done: most of the slack is gone. Checking through the full range will show what fine-tuning is left.
7. Tilt the seat back and forth through its whole range and listen to the lock tooth: it must not scrape.  
   *Tool:* Hands and eyes → *Part:* Tilt lock (rocker/teeth) (also accepted: Tilt trigger)  
   *Mini-game:* meter  
   *After the step:* The tilt must lock in any position, and the tooth must not scrape against the teeth.
8. Back the adjuster out a little more — until the tooth stops chattering and the trigger has no play.  
   *Tool:* Hands and eyes → *Part:* Tilt cable (also accepted: Tilt trigger, Tilt lock (rocker/teeth))  
   *After the step:* Ki: the locking tooth sits fully in the teeth and doesn't chatter at any tilt position.
9. Tighten the locknut against the adjuster body to secure your adjustment. Don't let the adjuster turn.  
   *Tool:* Crescent wrench → *Part:* Tilt cable (also accepted: Tilt trigger, Tilt lock (rocker/teeth))  
   *After the step:* If you turn the adjuster or the body, you'll ruin the setting you just found.
10. Return the seat to the tilt position she needs and insert the lock pin into the trigger.  
   *Tool:* Hands and eyes → *Part:* Tilt trigger (also accepted: Tilt lock (rocker/teeth))  
   *Hint:* Barty: “Just lock the trigger OPEN and go have some tea, let it settle itself!”  
   *After the step:* The tilt is chosen for the task: resting, eating, pressure relief. Ki: after positioning, the trigger is locked with the pin — so the tilt can't release by accident.  
   *If wrong:* You must never leave a person in the chair with the triggers locked open: they could tip over.
11. Squeeze the trigger lightly and push the handles: the tilt must not release.  
   *Tool:* Hands and eyes → *Part:* Tilt trigger (also accepted: Tilt lock (rocker/teeth))  
   *After the step:* The pin holds: the trigger doesn't release the tilt.

**Test:** The grandson presses the trigger: the chair tilts smoothly and locks firmly in any position. Nothing creeps or rustles, and the trigger returns on its own.  
**What you learn:** Ki Mobility Focus CR: a kinked tilt cable isn't adjusted but replaced, and routed with a minimum of bends. The adjuster is set so there's no slack and the tooth sits fully in the teeth of the rotating frame. Cables are checked every week. You must never leave a person in the chair with the triggers locked open. Slopes — no steeper than 9°.  
**Client says:** Agatha: “Mm-hm. Now I tilt smoothly, like the moon setting. Thank you, master. You're accepted into my constellations.”  

---

### 14. A red code on the joystick — and it won't move — Variant 1/3
- **Client:** Saira the Lizardfolk Cartographer  
- **Wheelchair:** WHILL Model C2 (omni-wheels, solid rear tires)  
- **Symptom:** Saira turns on her WHILL, a red number flashes on the joystick display, a beep sounds — and the wheelchair shuts itself off. “It was running this morning! I even wrote it down!”

**Inspection clues (what the player sees)**

- *Joystick (control box)* — Joystick display: a red “02” with a vertical bar, then everything goes dark.
- *Joystick knob (stick)* — The joystick moves smoothly and returns to center on its own. But Saira switches the chair on with her map tube resting on the joystick — the tube pushes the knob.
- *Flip-up armrest* — The armrests are lowered and latched.
- *Freewheel lever* — The freewheel levers are up — the brakes are locked.
- *Battery* — The battery is clicked into place, charge nearly full.
- *Tire* — The rear tires are airless — nothing to inflate, tread is fine.

**Diagnosis options**

- ✅ (correct) Code 02: joystick not in neutral at power-on
- ❌ Battery is flat — the chair shuts itself off — Low charge is codes 05/06, and the battery is nearly full.
- ❌ Brakes are released — a safety cut-out kicked in — That would be code 03. The levers are up — the brakes are locked.

**Repair steps**

1. Find the code from the joystick display in the WHILL manual's code table.  
   *Tool:* Hands and eyes → *Part:* Joystick (control box)  
   *Mini-game:* meter  
   *After the step:* Some codes you clear yourself; replacing parts is for the dealer. But the table always comes first.
2. Make sure the power is off: the display has gone dark.  
   *Tool:* Hands and eyes → *Part:* Joystick (control box)  
   *After the step:* A switched-off wheelchair won't jerk from an accidental touch.
3. Clear off everything pressing on the joystick knob: the map tube, a bag, the edge of a cloak.  
   *Tool:* Hands and eyes → *Part:* Joystick knob (stick) (also accepted: Joystick (control box))  
   *After the step:* It takes just 1 N to move the joystick — the weight of a small apple.
4. Move the joystick to ensure it moves smoothly and returns to center on its own.  
   *Tool:* Hands and eyes → *Part:* Joystick knob (stick)  
   *After the step:* A daily inspection item from the manual.
5. Wipe the joystick with a cloth dampened with 70% alcohol — no water or solvents.  
   *Tool:* Cloth → *Part:* Joystick (control box) (also accepted: Joystick knob (stick))  
   *After the step:* Only the wheels can be washed with water; the joystick and electronics cannot.
6. Check that the freewheel levers are up (brakes locked).  
   *Tool:* Hands and eyes → *Part:* Freewheel lever  
   *After the step:* Otherwise code 03 will pop up next.
7. Turn on the power without touching the joystick knob. Hand on the joystick only afterwards.  
   *Tool:* Hands and eyes → *Part:* Joystick (control box)  
   *Hint:* Barty: “Hold the joystick forward while you turn it on — it'll go faster!” — no: don't touch the joystick at power-on, or you'll get code 02.  
   *After the step:* A one-second pause after power-on — and no codes.

**Test:** The display shows the charge, no “02”. Saira starts off smoothly and does a lap around the workshop.  
**What you learn:** Codes 01–04 on the WHILL C2 are safeguards against accidental starts: a raised joystick armrest, a deflected joystick, released brakes, a connected charger. These aren't faults: remove the cause and turn it on again. The C2's rear tires are airless — they are not inflated.  
**Client says:** Saira: “Logged it in the journal: ‘map tube — NOT on the joystick’. Thanks, bone master!”  

---

### 14. A red code on the joystick — and it won't move — Variant 2/3
- **Client:** Saira the Lizardfolk Cartographer  
- **Wheelchair:** WHILL Model C2 (omni-wheels, solid rear tires)  
- **Symptom:** Saira turns on her WHILL, a red number flashes on the joystick display, a beep sounds — and the wheelchair shuts itself off. “It was running this morning! I even wrote it down!”

**Inspection clues (what the player sees)**

- *Joystick (control box)* — Joystick display: a red “01”, a beep, the wheelchair shuts off.
- *Flip-up armrest* — The right (joystick) armrest is lowered, but not until it clicks: the latch lever moves stiffly, and there's desert sand in the base.
- *Joystick knob (stick)* — The joystick is centered and moves smoothly.
- *Battery* — The battery is clicked into place, charge full.
- *Freewheel lever* — The freewheel levers are up — the brakes are locked.
- *Seat* — The seat sits squarely on the post, the latch lever is down.

**Diagnosis options**

- ✅ (correct) Code 01: the joystick armrest isn't in position
- ❌ The joystick was touched at power-on — protection kicked in — That is code 02. Here it's 01 — it's the armrest.
- ❌ A motor failed — the chair can't move off — Motor errors are codes 60–86. Code 01 is a safeguard, not a fault.

**Repair steps**

1. Find the code from the joystick display in the WHILL manual's code table.  
   *Tool:* Hands and eyes → *Part:* Joystick (control box)  
   *Mini-game:* meter
2. Make sure the power is off: the display has gone dark.  
   *Tool:* Hands and eyes → *Part:* Joystick (control box)  
   *After the step:* The armrest is moved only on a switched-off wheelchair.
3. Inspect the armrest base and the latch lever: what's stopping it from latching?  
   *Tool:* Hands and eyes → *Part:* Flip-up armrest  
   *After the step:* Manual: a stiff latch lever = dust and sand in the base.
4. Brush out the armrest base.  
   *Tool:* Brush/tweezers → *Part:* Flip-up armrest  
   *Hint:* Barty: “Douse the hinge with machine oil, nice and thick!” — no: the manual forbids lubricant and wax on moving parts — sand sticks to them.  
   *After the step:* Dry cleaning only (brush or blower bulb): lubricant is sticky and collects sand.
5. Rotate the armrest forward until it clicks and check that it's locked.  
   *Tool:* Hands and eyes → *Part:* Flip-up armrest  
   *After the step:* Keep your fingers away from the hinge: it's easy to pinch them there.
6. Turn on the power without touching the joystick.  
   *Tool:* Hands and eyes → *Part:* Joystick (control box)  
   *After the step:* No code — the joystick is in the operating position.

**Test:** The armrest sits with a clear click, the display shows the charge. Saira transfers in from the side and back — everything works.  
**What you learn:** The WHILL C2 joystick sits on a flip-up armrest: it is raised to transfer in from the side. If the armrest is not latched, the wheelchair shows code 01 and won't drive. A stiff latch lever is cleaned with a brush or blown out, and no lubricant is used.  
**Client says:** Saira: “Desert sand — in every crevice. Now I know where my brush is. Thanks!”  

---

### 14. A red code on the joystick — and it won't move — Variant 3/3
- **Client:** Saira the Lizardfolk Cartographer  
- **Wheelchair:** WHILL Model C2 (omni-wheels, solid rear tires)  
- **Symptom:** Saira turns on her WHILL, a red number flashes on the joystick display, a beep sounds — and the wheelchair shuts itself off. “It was running this morning! I even wrote it down!”

**Inspection clues (what the player sees)**

- *Joystick (control box)* — Joystick display: a red “10”, a beep, the wheelchair shuts off.
- *Seat* — The seat sits on the post, but Saira recently removed it for a trip in a cart.
- *Seat connector* — There's sand and fine dust on the connector contacts between the seat and the base.
- *Battery* — The battery is in and fully charged. The power has already been reset (battery out for 10 s) — code 10 came back.
- *Freewheel lever* — The freewheel levers are up — the brakes are locked.
- *Joystick knob (stick)* — The joystick is centered and moves smoothly.

**Diagnosis options**

- ✅ (correct) Code 10: communication fault at the seat connector
- ❌ The battery froze — it can't hold voltage in the cold — Cold is code 14: the wheelchair just drives slower, it doesn't shut off.
- ❌ Replace the joystick and the controller at once — Replacing the joystick, the seat cable or the controller is the last item in the table, and it's dealer work.

**Repair steps**

1. Find the code from the joystick display in the WHILL manual's code table.  
   *Tool:* Hands and eyes → *Part:* Joystick (control box)  
   *Mini-game:* meter  
   *After the step:* Per the table, code 10 starts with a power reset. We've already done it: switched off, took the battery out for 10 s, put it back, switched on after 5 s — the code came back. So it's the seat connector.
2. Make sure the power is off (the display has gone dark), press the release button and take the battery out.  
   *Tool:* Hands and eyes → *Part:* Battery (also accepted: Joystick (control box))  
   *After the step:* The battery is only removed with the chair switched off, and the seat only with the battery out. It weighs 2.7 kg — don't drop it.
3. Check: the floor is level, the freewheel levers are up.  
   *Tool:* Hands and eyes → *Part:* Freewheel lever  
   *After the step:* Disassembly is done on a level floor, without the battery and with the brakes locked.
4. Pull the seat release lever, lift the seat straight up by the armrests and set it down cushion side up.  
   *Tool:* Hands and eyes → *Part:* Seat  
   *Hint:* Barty: “Flip the seat upside down — it's easier!” — no: that's how you break the joystick.  
   *After the step:* Lever up — the seat is no longer locked to the post. Cushion-up: nothing should press on the joystick.
5. Inspect the contacts of the connector between the seat and the base.  
   *Tool:* Hands and eyes → *Part:* Seat connector  
   *After the step:* Sand and dust on the contacts. The connector is magnetic: keep a pacemaker no closer than 20 cm.
6. Sweep the sand off the connector contacts with a brush.  
   *Tool:* Brush/tweezers → *Part:* Seat connector  
   *After the step:* Don't touch the contacts with fingers or metal.
7. Wipe the connector's contact surface with a dry cloth.  
   *Tool:* Cloth → *Part:* Seat connector  
   *After the step:* Connectors must not get wet — dry cleaning only.
8. Remove the cushion, set the seat straight onto the post, checking through the inspection window, and lower the seat locking lever.  
   *Tool:* Hands and eyes → *Part:* Seat  
   *After the step:* The seat sits level and the lever sits across the seat — that means it's locked. Now put the cushion back.
9. Push the battery in until it clicks.  
   *Tool:* Hands and eyes → *Part:* Battery
10. After 5 s, switch the chair on without touching the joystick.  
   *Tool:* Hands and eyes → *Part:* Joystick (control box)  
   *After the step:* No code — the connection is back. Had the code stayed, the table's next step would be a new joystick or cables — dealer work.

**Test:** The display is clean, no code. Saira drives a figure eight between the workbenches — the connection holds.  
**What you learn:** Code 10 is a communication fault through the connector between the seat and the base. WHILL table: remove the battery for 10 seconds; reinstall the seat; clean the contacts. If that doesn't help, the dealer replaces the joystick, cables or controller. The connector is magnetic — keep a pacemaker no closer than 20 cm.  
**Client says:** Saira: “Ten is my least favorite number. It was. Thank you!”  

---

### 15. Won't charge after winter
- **Client:** Matilda the Badger Beekeeper  
- **Wheelchair:** Permobil F5 Corpus (front-wheel drive, 2×12 V SLA)  
- **Symptom:** Matilda's wheelchair sat in a cold garden shed all winter. In spring Matilda plugged in the charger — and nothing: the joystick is dark, no charge. “I did everything by the instructions!”

**Inspection clues (what the player sees)**

- *Main circuit breaker* — The main circuit breaker lever at the back is in the OFF position. Matilda switched it off for the winter, as the manual says.
- *Battery* — The batteries were fully charged in autumn. Now not a single bar lights up: the circuit is cut off.
- *Joystick (control box)* — The joystick is dark. The charging socket on the front of the joystick is clean and dry.
- *Freewheel lever* — The freewheel levers are in the “drive” position.
- *Tire* — The drive-wheel tires are noticeably soft: the pressure dropped after the frosts.
- *Motor* — The motors are cold but intact.
- *Frame* — There's frost on the frame. The thermometer on the shed wall reads about +1 °C.

**Diagnosis options**

- ✅ (correct) The main breaker is off, and the shed is below +5 °C
- ❌ The batteries died over the winter — replace the pair right away — They were fully charged in autumn, and the circuit is now cut off by the breaker. Switch it on first.
- ❌ The charging breaker burned out — open up the electronics — The charging breaker resets itself after 5 minutes. And only a technician touches the electronics.

**Repair steps**

1. Set the joystick to “off” with its power button: the main breaker is only handled with the joystick off. A dark screen proves nothing: the breaker is just cutting the power right now.  
   *Tool:* Hands and eyes → *Part:* Joystick (control box)  
   *After the step:* Work on the main circuit breaker only with the joystick switched off.
2. The chair spent the winter in a shed: look at the batteries and compare the shed temperature with the manual.  
   *Tool:* Hands and eyes → *Part:* Battery (also accepted: Frame)  
   *Mini-game:* meter  
   *After the step:* Cold and damp stop the batteries from charging fully and corrode the contacts.
3. On a level floor, with a helper, engage freewheel: on the F5, both levers down (wheelchair off).  
   *Tool:* Hands and eyes → *Part:* Freewheel lever  
   *After the step:* In freewheel the brakes are off — only on level ground and with someone holding the wheelchair. Other wheelchairs may have a single lever, one that goes up, or one that turns — check the manual for your model.
4. Roll the wheelchair to the dry, warm workshop, holding it from the side.  
   *Tool:* Hands and eyes → *Part:* Frame  
   *Hint:* Barty: “Just charge it in the shed, there's a socket!” — no: below +5 °C the batteries won't take a full charge.  
   *After the step:* The wheelchair weighs 189 kg: roll it slowly and with two people.
5. Disengage freewheel: levers up, wheelchair off.  
   *Tool:* Hands and eyes → *Part:* Freewheel lever  
   *After the step:* An F5 can't drive in freewheel — and the brakes don't hold.
6. Switch on the main circuit breaker with the lever at the back of the wheelchair.  
   *Tool:* Hands and eyes → *Part:* Main circuit breaker  
   *After the step:* It's switched off for winter storage, but you need it on to charge. If it trips again — call service.
7. Connect the charger first to the socket on the front of the joystick, then to the wall outlet.  
   *Tool:* Charger → *Part:* Joystick (control box)  
   *Hint:* Barty: “Wall outlet first, then the wheelchair — what's the difference?” There is a difference: the manual says the opposite.  
   *After the step:* Only the stock Permobil charger. If charging doesn't start, wait 5 minutes: the charging breaker resets itself.
8. While it charges, inflate the drive tires through the valves to 250 kPa.  
   *Tool:* Pump → *Part:* Tire (also accepted: Valve)  
   *Mini-game:* pump  
   *After the step:* Check the pressure once a week and after a sharp temperature change. An overinflated tire can burst.
9. Charge is full — unplug the charger: while it's connected, the F5 won't drive.  
   *Tool:* Charger → *Part:* Battery (also accepted: Joystick (control box))  
   *After the step:* When the chair goes back into storage: charge it fully and switch the breaker off; once a month switch it on and top up the batteries.

**Test:** The charge indicator on the joystick is full, the tires are firm. Matilda does a lap around the workshop and stops right by the jar of honey.  
**What you learn:** Before long storage, charge the F5 fully and switch off the main circuit breaker. Once a month, switch the breaker on, charge the batteries and switch it off again. Store and charge in a dry place no lower than +5 °C. Connect the charger to the wheelchair first, then to the wall outlet. Drive-wheel tires — 250 kPa (36 psi).  
**Client says:** Matilda: “So switching the breaker off is right, you just have to switch it back on later! Here's some honey, master, and don't argue.”  

---

### 16. After the library the chair acts up — Variant 1/2
- **Client:** Count Draculescu  
- **Wheelchair:** Quantum Q6 Edge 2.0 (mid-wheel drive, iLevel seat elevator)  
- **Symptom:** The Count spent the night in his library: raising the seat to the top shelves, reclining to read. Now the chair “won't drive like before”: it crawls, or won't move at all, and a restriction icon glows on the joystick. “The night is short, master. I must reach the cellar before dawn. For books.”

**Inspection clues (what the player sees)**

- *Seat elevator* — The seat sits three fingers above the bottom stop. Between the lift frame and the base: a thick leather-bound folio.
- *Joystick (control box)* — Joystick on, no error codes. The YELLOW “reduced speed” icon is lit: the controller thinks the seat is elevated.
- *Seat* — Cushion and backrest are fine, the backrest is nearly upright. Crumbs of old binding on the seat.
- *Connectors/wiring* — The lift harness lies free, connectors tight, no green corrosion.
- *Battery* — Battery gauge full: the Count charged it all day while he slept.
- *Freewheel lever* — Both freewheel levers are up — drive mode.

**Diagnosis options**

- ✅ (correct) The seat didn't reach the stop: a book under the lift — the controller sees “elevated”
- ❌ Red drive lockout because of seat tilt — The icon is yellow, not red: driving is allowed, but at quarter speed.
- ❌ The batteries ran down — the chair is saving power — The charge is full, and a flat battery would give a Q-Logic code, not a speed icon.

**Repair steps**

1. Put the chair on level floor: nothing around the lift, nothing above the seat.  
   *Tool:* Hands and eyes → *Part:* Seat elevator  
   *After the step:* Q6 Edge 2.0 manual: move the seat only on a level surface, with the area around it clear.
2. Check the joystick icon against the Q-Logic 3 table.  
   *Tool:* Hands and eyes → *Part:* Joystick (control box)  
   *Mini-game:* meter  
   *After the step:* Read the indicator before touching the mechanics: it tells you WHAT the controller sees.
3. Ask the Count to move to the armchair by the fireplace and switch the joystick off.  
   *Tool:* Hands and eyes → *Part:* Joystick (control box)  
   *After the step:* Nobody looks under the lift with a person in the seat and the power on.
4. Look under the seat with a flashlight: the seat hasn't reached the stop, there is a folio under the lift frame.  
   *Tool:* Hands and eyes → *Part:* Seat elevator  
   *Hint:* Barty: “Yank the book out hard — the seat will drop by itself!” — no: fingers never go between the lift frame and the base. Raise the seat a little first.  
   *After the step:* The lift is full of pinch points, even when still. Look with your eyes, hands outside.
5. Switch the joystick on, select “elevate” with key 2 and push the joystick forward to raise the seat a hand's width.  
   *Tool:* Hands and eyes → *Part:* Joystick (control box) (also accepted: Seat elevator)  
   *After the step:* Joystick: forward is up, back is down. Raise it just enough for the folio to come out freely.
6. Turn off the joystick.  
   *Tool:* Hands and eyes → *Part:* Joystick (control box)  
   *After the step:* Hands near the mechanism only with the chair powered off.
7. Take the folio out from under the lift frame. Hands on the book only, not in the mechanism.  
   *Tool:* Hands and eyes → *Part:* Seat elevator (also accepted: Seat)  
   *After the step:* A heavy, five-hundred-year-old book. A separate word for the Count: nothing goes under the seat.
8. Switch the joystick on, select “elevate” and hold the joystick back until the seat sits on the stop; once it stops — release at once.  
   *Tool:* Hands and eyes → *Part:* Joystick (control box) (also accepted: Seat elevator)  
   *After the step:* Never run the lift motor more than a couple of seconds after the stop — it overheats and strains the mechanism. Yellow is off, the indicator is green — full speed: cellar and doorsteps allowed.
9. Check the lift connectors and harness: tight, no corrosion, not pinched anywhere.  
   *Tool:* Hands and eyes → *Part:* Connectors/wiring (also accepted: Seat elevator)  
   *After the step:* A pre-ride check from the manual. A cracked connector is a job for the service center only.

**Test:** The seat is on its stop, the icon is green. The Count rolls out of the workshop at full speed, cape billowing, the bat barely keeping up.  
**What you learn:** A yellow icon is not a fault: the controller thinks the seat is elevated and holds quarter speed. First check whether the seat has reached its stop and whether something is under the lift. Remove the object after raising the seat a little and switching the power off, and never run the lift motor past the stop.  
**Client says:** Draculescu: “The folio is intact and my speed is back. You are admitted as a reader of my library. Night hours.”  

---

### 16. After the library the chair acts up — Variant 2/2
- **Client:** Count Draculescu  
- **Wheelchair:** Quantum Q6 Edge 2.0 (mid-wheel drive, iLevel seat elevator)  
- **Symptom:** The Count spent the night in his library: raising the seat to the top shelves, reclining to read. Now the chair “won't drive like before”: it crawls, or won't move at all, and a restriction icon glows on the joystick. “The night is short, master. I must reach the cellar before dawn. For books.”

**Inspection clues (what the player sees)**

- *Backrest (posts, upholstery)* — The backrest is reclined far back — some thirty degrees off vertical. The Count read lying down and “brought it back up by eye”.
- *Joystick (control box)* — Joystick on, no codes. The RED “full drive lockout” icon is lit: push the joystick forward and the chair won't budge.
- *Seat elevator* — The seat is down on its stop. Nothing under the lift.
- *Seat* — Seat tilt is nearly zero, the cushion is in place.
- *Battery* — Battery gauge full.
- *Connectors/wiring* — Backrest harness and connectors tight, no chafing.

**Diagnosis options**

- ✅ (correct) The backrest is reclined beyond 20° — the controller locked out driving (red lockout)
- ❌ The seat is elevated — the controller holds quarter speed — The seat is down and the icon is red, not yellow: this is a full lockout, not a slowdown.
- ❌ The batteries are flat — the chair won't move — The charge is full; a flat battery would give a low-battery code, not a red posture icon.

**Repair steps**

1. Put the chair on level floor: nothing around the seat.  
   *Tool:* Hands and eyes → *Part:* Seat elevator  
   *After the step:* The seat is moved only on a level surface.
2. Check the joystick icon against the Q-Logic 3 table.  
   *Tool:* Hands and eyes → *Part:* Joystick (control box)  
   *Mini-game:* meter  
   *After the step:* Red is not a fault but a ban: the controller sees an unsafe posture.
3. Look at the backrest: reclined well past vertical.  
   *Tool:* Hands and eyes → *Part:* Backrest (posts, upholstery)  
   *After the step:* More than 20° of recline and TRU-Balance 3 locks out driving. Tip-over protection.
4. Select “recline” with key 2 and push the joystick forward to raise the backrest until the icon turns green.  
   *Tool:* Hands and eyes → *Part:* Joystick (control box) (also accepted: Backrest (posts, upholstery))  
   *After the step:* The joystick drives the backrest actuator. Under 20° the lockout clears: the controller itself switches the red icon to green.
5. Check the seat tilt: also under 20°?  
   *Tool:* Hands and eyes → *Part:* Seat (also accepted: Seat elevator)  
   *After the step:* Tilt triggers the same lockout. Check both axes.
6. Check the backrest harness and connectors: tight, no chafing.  
   *Tool:* Hands and eyes → *Part:* Connectors/wiring  
   *After the step:* A check from the manual. A chafed harness is for the service center only.
7. To test, raise the seat with the joystick — yellow icon; lower it to the stop — green.  
   *Tool:* Hands and eyes → *Part:* Seat elevator (also accepted: Joystick (control box))  
   *After the step:* Yellow is a slowdown, red is a ban. The Count must tell them apart himself.
8. Tell the Count: reading reclined is fine, driving reclined is not. The lockout is never bypassed.  
   *Tool:* Hands and eyes → *Part:* Joystick (control box)  
   *Hint:* Barty: “Have the service center reprogram the lockout — then ride lying down!” — no: the manual forbids bypassing or reprogramming the inhibits.  
   *After the step:* Factory inhibits are never disabled or reprogrammed — they are tip-over protection.

**Test:** The backrest is up, the icon is green. The Count pulls away, circles the workshop and bows ceremoniously — sitting upright.  
**What you learn:** A red icon is a driving ban: seat tilt or recline beyond 20° (or recline beyond 125°) locks out both the lift and driving. Restore the posture and the controller goes green by itself. Yellow is different: the seat is elevated, we drive at quarter speed. The inhibits are never bypassed.  
**Client says:** Draculescu: “Sitting upright, like in a portrait. Well, portraits are reading too. My thanks, master.”  

---

### 17. Raised the seat — the wheel locks won't hold
- **Client:** Baba Yaga  
- **Wheelchair:** Vermeiren D100 (folding, steel)  
- **Symptom:** Yaga raised the seat “to see farther from the hut window.” Now the wheelchair rolls downhill on its own, even with the locks on, and the front casters wobble while moving.

**Inspection clues (what the player sees)**

- *Wheel lock* — The lever is clicked shut, but the lock shoe barely touches the tire: the wheel now sits lower relative to the frame.
- *Axle (QR)* — The axle plate has been moved two holes lower than before — into holes 3 and 4, the 530 mm seat position. The seat is not parallel to the floor.
- *Caster stem* — The front forks are still in the old, top hole A (the fork holes A, B, C run top to bottom) and sit at an angle instead of vertical to the floor.
- *Caster (front)* — The casters are intact, but they wobble while moving because the fork is tilted.
- *Rear wheel* — The quick-release axle button is locked in, the wheel holds firmly.
- *Tire* — The tires are solid polyurethane: no pumping needed. The tread is clean, no oil or dirt.

**Diagnosis options**

- ✅ (correct) Seat raised, but the forks and locks weren't reset
- ❌ Worn lock shoes — replace the wheel locks — The wheel locks are fine, they just don't reach the tire: the wheel was lowered relative to the frame, but the lock stayed where it was.
- ❌ The cross-brace under the seat is loose — The cross-brace holds the frame firmly. The casters wobble because the fork is tilted.

**Repair steps**

1. Release the wheel lock and remove the rear wheel: press the button in the center of the hub.  
   *Tool:* Hands and eyes → *Part:* Rear wheel (also accepted: Axle (QR))  
   *After the step:* Only remove a wheel with the lock released.
2. Look: the axle has been moved two holes lower than before while the forks stayed in the old one — compare with the seat-height table.  
   *Tool:* Hands and eyes → *Part:* Axle (QR) (also accepted: Caster stem)  
   *Mini-game:* meter  
   *After the step:* On the D100, height is changed by moving the wheels: each height has its own hole, both at the back and at the front.
3. Check that the axle bushings are tight (hint: they are shaped like hexagonal nuts).  
   *Tool:* Socket wrench → *Part:* Axle (QR)  
   *After the step:* The D100 manual says to check the bushings after moving the plate.
4. Unscrew the caster fork bolt, move the front wheel to the bottom hole C (the fork holes A, B, C run top to bottom) and tighten (hint: the bolt has a six-sided head).  
   *Tool:* Socket wrench → *Part:* Caster stem (also accepted: Caster (front))  
   *Hint:* Barty: “Just leave it, it wobbles — that means it's fun!”  
   *After the step:* The wheel should spin easily, but with no play.  
   *If wrong:* The fork is moved with a socket wrench: unscrew the bolt, move it, tighten.
5. Fit the rear wheel: hold the button down, push the axle all the way in, release, and tug the wheel.  
   *Tool:* Hands and eyes → *Part:* Rear wheel (also accepted: Axle (QR))  
   *After the step:* The wheel must not come off without pressing the button.
6. Look from the side: the fork must be vertical to the floor.  
   *Tool:* Hands and eyes → *Part:* Caster stem  
   *After the step:* A tilted fork makes the casters wobble while moving.
7. Pull the wheel lock lever back and loosen the lock bolts (hint: the bolts have a six-sided hole in their heads).  
   *Tool:* Hex key (Allen wrench) → *Part:* Wheel lock  
   *After the step:* The bolts are loosened so the lock can slide along its rail.
8. Slide the wheel lock along the rail toward the wheel.  
   *Tool:* Hands and eyes → *Part:* Wheel lock  
   *After the step:* The wheel is lower now — the lock has to catch up with the tire.
9. Tighten the wheel lock bolts (hint: the bolts have a six-sided hole in their head).  
   *Tool:* Hex key (Allen wrench) → *Part:* Wheel lock  
   *After the step:* The lock is in its new place; tighten the bolts so it doesn't slide.
10. Engage the wheel locks and push the wheelchair hard: the wheels must not turn.  
   *Tool:* Hands and eyes → *Part:* Tire (also accepted: Wheel lock, Rear wheel)  
   *Hint:* Barty: “Can I use them to slow down on a hill?” No: these are parking locks, not for braking while moving.  
   *After the step:* If a wheel turns — repeat the adjustment.  
   *If wrong:* The test is simple: engage the lock and push the wheelchair.

**Test:** Yaga locks the wheelchair on the hut's porch and bounces on the seat: it doesn't budge. She releases the locks and rolls the chair — and the casters roll straight, no wobble.  
**What you learn:** The D100 has three seat heights: 470, 500 and 530 mm. Height is changed by moving the wheels, both at the back and at the front: the forks must end up vertical to the floor. After that, the wheel locks are adjusted again. The top hole of the plate is for the drum brake, not for the axle.  
**Client says:** Baba Yaga: “Well, dearie, you've done me proud! I'll give my mortar to a museum — now I fly in a wheelchair.”  

---

### 18. Crunchy and stiff after the sea
- **Client:** Olga the Mermaid  
- **Wheelchair:** Panthera X3 (ultralight, carbon)  
- **Symptom:** Olga spent all day racing along the pier and the beach. Now a front caster crunches, the rear wheel is hard to take off — the axle button sticks — and the lock won't hold on wet boards.

**Inspection clues (what the player sees)**

- *Caster (front)* — The caster spins stiffly and crunches: sand and hair between the wheel and the fork, salt on the outside of the bearings.
- *Caster stem* — The fork is intact, but a salty crust has built up on the spacers.
- *Axle (QR)* — The quick-release axle button is stiff to press: sand and salt inside, no lubricant left.
- *Tire* — The tires are soft: the pressure is clearly below spec.
- *Wheel lock* — The engaged lock barely presses the soft tire, and the wheel turns.

**Diagnosis options**

- ✅ (correct) Sand and salt in the caster and axle, soft tires
- ❌ Broken bearing — replace the whole caster — The bearing is fine, it's just clogged with sand and salt. It gets cleaned and lubricated.
- ❌ The carbon frame cracked after a wave — The frame is intact. The caster crunches, and the quick-release axle is stiff.

**Repair steps**

1. Undo the axle bolt of the front caster wheel with two 4 mm hex keys and take the wheel out (hint: the bolt has a six-sided hole in its head).  
   *Tool:* Hex key (Allen wrench) → *Part:* Caster (front)  
   *After the step:* Hold the bolt from both sides: one key holds, the other turns.
2. Clean the sand and hair off the spacers between the wheel and the fork.  
   *Tool:* Brush/tweezers → *Part:* Caster stem (also accepted: Caster (front))  
   *Hint:* Barty: “Sand is almost a lubricant, just a hard one!”  
   *After the step:* Panthera: hair and dust in the fork damage the caster bearings.  
   *If wrong:* Sand is cleaned out with a brush or tweezers.
3. Wipe the outside of the caster bearings with a cloth.  
   *Tool:* Cloth → *Part:* Caster (front)  
   *After the step:* First remove the salt, then lubricate.
4. Put one drop of oil into each caster bearing.  
   *Tool:* Lubricant → *Part:* Caster (front)  
   *After the step:* The manual recommends a general-purpose oil like CRC 5-56.
5. Inspect the bolt thread before reassembly.  
   *Tool:* Hands and eyes → *Part:* Caster (front)  
   *Mini-game:* meter  
   *After the step:* The thread should still have threadlocker glue on it: blue, red or green.
6. Put the caster back and tighten with the 4 mm hex key: it should spin easily (hint: the bolts have a six-sided hole in their heads).  
   *Tool:* Hex key (Allen wrench) → *Part:* Caster (front)  
   *After the step:* Tightened? Spin it: no crunching and no sticking.
7. Press the axle button and remove the rear wheel, pulling it straight off.  
   *Tool:* Hands and eyes → *Part:* Axle (QR)  
   *After the step:* A sticky button means the axle needs lubricant.
8. Put a few drops of oil on the quick-release mechanism in the axle bushing.  
   *Tool:* Lubricant → *Part:* Axle (QR)  
   *After the step:* After sand, rain and salt water, the axle is lubricated more often than once a month.
9. Push the wheel on until it clicks: the button should pop out; pull the wheel toward you.  
   *Tool:* Hands and eyes → *Part:* Axle (QR)  
   *After the step:* The wheel must not come off without pressing the button.
10. Inflate the tires to the pressure in the manual.  
   *Tool:* Pump → *Part:* Tire (also accepted: Valve)  
   *Mini-game:* pump  
   *After the step:* The lock only holds on a properly inflated tire.
11. Loosen the lock mount on both sides with a 12 mm wrench and set the lock along the rail.  
   *Tool:* Crescent wrench → *Part:* Wheel lock  
   *Mini-game:* gap  
   *After the step:* When engaged, the lock shoe should press about 4 mm into the tire.
12. Check that the shoes sit the same on both sides, then tighten the lock mount with the 12 mm wrench.  
   *Tool:* Crescent wrench → *Part:* Wheel lock  
   *After the step:* The X3 has one lock for both wheels: one handle instead of two.

**Test:** Olga rolls onto the wet pier, sets the lock and waves her tail: she stays put. The caster spins silently, and the rear wheel comes off with one button.  
**What you learn:** Panthera: sand and salt water mean cleaning more often than usual. The caster fork is cleaned of hair and sand, the bearings get a drop of oil each, and the quick-release axle is lubricated after sand, salt and rain. Tires — 8 bar: the lock only holds on an inflated tire.  
**Client says:** Olga: “Thank you! Now I'm queen of the waves — in the sea and on the shore.”  

---

### 19. Stuck in a swamp — pulls to the side
- **Client:** Leshy  
- **Wheelchair:** Magic Mobility Extreme X8 (all-wheel drive, off-road)  
- **Symptom:** Leshy got stuck in a bog and kept pushing the joystick for a long time. The wheelchair stopped, and once it cooled down it drove again — but it pulls to the left, and grass is sticking out of the wheels.

**Inspection clues (what the player sees)**

- *Motor* — The left front motor is still warm. Grass and thin twigs are wound around it.
- *Tire* — The left tires are soft, the right ones are at the off-road pressure: the pressure is uneven.
- *Axle (QR)* — A long sedge stem is wound around the axles.
- *Rim* — The left front wheel nuts are tightened less than the others.
- *Freewheel lever* — The freewheel levers are in the “drive” position.
- *Joystick (control box)* — The joystick is fine: it springs back to center, and the boot is intact.

**Diagnosis options**

- ✅ (correct) The motor overheated in the bog, uneven tires
- ❌ The joystick broke — that's why it pulls left — The joystick works. It pulls because of uneven tire pressure.
- ❌ Dead batteries — fit new ones right away — The wheelchair stopped because the motor overheated, not because of the batteries.

**Repair steps**

1. Switch the chair off with the joystick's power button and let the motor cool: don't push the joystick if the wheels aren't moving.  
   *Tool:* Hands and eyes → *Part:* Joystick (control box)  
   *Hint:* Barty: “Push harder, maybe it'll get out!”  
   *After the step:* Never spin the wheels for more than a few seconds: the motor overheats and gets damaged.  
   *If wrong:* First switch the wheelchair off and let the motor cool.
2. Feel the motor: if it's hot, we wait until it cools.  
   *Tool:* Hands and eyes → *Part:* Motor  
   *After the step:* Overheat protection saves the motor and the controller.
3. Pull out the grass and twigs around the motors and axles.  
   *Tool:* Brush/tweezers → *Part:* Axle (QR) (also accepted: Motor)  
   *After the step:* The manual says to check once a week that nothing is clogging the motors and axles.
4. Check the pressure in all four tires with a gauge.  
   *Tool:* Pressure gauge → *Part:* Tire  
   *After the step:* Uneven pressure pulls the wheelchair to one side.
5. Inflate the left tires to the off-road pressure — the same as the right ones.  
   *Tool:* Pump → *Part:* Tire (also accepted: Valve)  
   *Mini-game:* pump  
   *After the step:* Off-road, lower pressure gives better grip. But all four tires must be the same.
6. Check the torque on the wheel nuts with a socket torque wrench.  
   *Tool:* Socket wrench → *Part:* Rim (also accepted: Axle (QR), Tire)  
   *Mini-game:* meter  
   *After the step:* Wheel nuts are tightened to the torque in the manual.
7. Check that the freewheel levers are in the “drive” position.  
   *Tool:* Hands and eyes → *Part:* Freewheel lever  
   *After the step:* In freewheel mode there are no brakes.
8. Switch the chair on with the joystick's power button and push the joystick gently: all the electric brakes should click.  
   *Tool:* Hands and eyes → *Part:* Joystick (control box)  
   *After the step:* A weekly check from the manual (§7.17): on a level floor with a meter of clear space around.

**Test:** Leshy rolls out onto a forest path and drives straight, without drifting to the side. The motors hum evenly.  
**What you learn:** Magic Mobility: if the wheelchair is stuck, don't push the joystick for more than a few seconds — the motor will overheat. Uneven tire pressure pulls the wheelchair to the side. Off-road, the pressure is lower, but the same in all tires. A power wheelchair stays out of water; if it gets wet, dry it right away.  
**Client says:** Leshy: “Oh, thank you, master! Now I can walk the forest... I mean, roll through it. Just not into the swamp.”  

---

### 20. Charging stops in the sun
- **Client:** Seneb the Mummy  
- **Wheelchair:** Quickie Nitrum + Alber e-motion power-assist wheels  
- **Symptom:** Seneb the Mummy charges the motor wheels right under the noon sun by the pyramid. A minute later the lights flash white, the wheel beeps four times — and charging stops.

**Inspection clues (what the player sees)**

- *Motor* — The wheel hub is hot. All five lights flash white, the wheel beeps four times. There is sand and metal dust in the magnetic charging socket.
- *Wheel lock* — The parking locks are released, even though the wheelchair is on charge.
- *Rear wheel* — The motorized wheels sit straight in their mounts, with no play.
- *Tire* — The pressure is the same in both wheels.
- *Axle (QR)* — The axles are clicked in.
- *Caster (front)* — The front casters spin freely.

**Diagnosis options**

- ✅ (correct) Charging stopped because of heat above +40 °C
- ❌ The battery in the hub burned out — open it up — Never open the battery in the wheel. By the error table, this is temperature, not a fault.
- ❌ The charger is faulty — borrow someone else's — Only the original Alber charger is allowed. And the signal is about heat, not the charger.

**Repair steps**

1. Match the hub lights and beeps (the e-motion motor) to the error table in the Alber manual.  
   *Tool:* Hands and eyes → *Part:* Motor (also accepted: Rear wheel)  
   *Mini-game:* meter  
   *After the step:* On the e-motion, each error has its own pattern of lights and beeps.
2. Unplug the charger from the wheel, then from the wall outlet, and switch off both wheels with the button on the hub.  
   *Tool:* Hands and eyes → *Part:* Motor (also accepted: Rear wheel)  
   *After the step:* The wheel first, then the wall outlet. Both wheels must be switched off before charging.
3. Push the wheelchair by its wheels into the shade, somewhere cool.  
   *Tool:* Hands and eyes → *Part:* Rear wheel (also accepted: Tire)  
   *Hint:* Barty: “Just wrap the wheels in Seneb's bandages — instant shade!”  
   *After the step:* Charge only at 0…40 °C, and don't leave the wheels in the sun or near heat sources.  
   *If wrong:* The wheelchair is rolled into the shade by hand.
4. Engage the wheelchair's parking locks.  
   *Tool:* Hands and eyes → *Part:* Wheel lock  
   *After the step:* The e-motion wheels have no brakes of their own. We charge them on the wheelchair with the locks engaged.
5. Wipe the magnetic charging socket with a dry cloth.  
   *Tool:* Cloth → *Part:* Motor (also accepted: Rear wheel)  
   *After the step:* The magnet attracts metal dust, and it blocks the contact. Only a dry cloth.
6. Plug the charger into the wall, then put the plug into the socket on the hub button: the magnet snaps it into place.  
   *Tool:* Charger → *Part:* Motor (also accepted: Rear wheel)  
   *After the step:* While charging, don't press on the pushrims — charging may stop.
7. Observe: the lights on the charger flash green and the wheel gives a short beep.  
   *Tool:* Hands and eyes → *Part:* Motor (also accepted: Rear wheel)  
   *After the step:* It's charging. One light on the wheel flashes white: that's the charge, not an error. Up to 6 hours, then it stops by itself.

**Test:** In the shade of the columns the charger lights flash green. Next morning Seneb rolls around the pyramid — the wheels help push with ease.  
**What you learn:** Alber e-motion wheels charge only at 0…40 °C; otherwise charging stops by itself: all lights flash white, 4 beeps. The wheels have no brakes of their own — use the wheelchair's parking locks. If a battery catches fire — no water: use sand or a Class D fire extinguisher.  
**Client says:** Seneb: “Three thousand years in a pyramid — and only now I learn that machines need shade. Thank you, master!”  

---

### 21. Uphill, the circuit breaker trips
- **Client:** Zmey Gorynych  
- **Wheelchair:** Pride Jazzy 614 (mid-wheel drive)  
- **Symptom:** Gorynych drives uphill to the castle — and the wheelchair freezes. The heads argue for a minute about whose fault it is, press the popped-out button — it drives, and on the next slope it stops again.

**Inspection clues (what the player sees)**

- *Main circuit breaker* — The main circuit breaker button on the front of the base has popped out: the protection has tripped.
- *Backrest (posts, upholstery)* — A heavy chest of gold is tied to the backrest — about forty kilograms.
- *Frame* — On the frame there's a label with the serial number and the user weight limit.
- *Tire* — The drive tires are soft: the pressure is lower than the number printed on the tire.
- *Battery* — The batteries are fully charged.
- *Joystick (control box)* — The joystick connector is plugged in firmly, the harness doesn't rub on the floor.
- *Joystick knob (stick)* — The joystick works and returns to center.

**Diagnosis options**

- ✅ (correct) Overload: Gorynych plus the chest weigh more than 136 kg
- ❌ A motor burned out — replace both at once — The motors are fine. The breaker trips to protect them from overload.
- ❌ Dead batteries — fit new ones — The batteries are charged. The wheelchair stops from overload, not from empty batteries.

**Repair steps**

1. Turn off the joystick.  
   *Tool:* Hands and eyes → *Part:* Joystick (control box)  
   *After the step:* Work on the circuit breaker only with the joystick switched off.
2. Untie the chest from the backrest: cargo counts toward the wheelchair's weight limit too.  
   *Tool:* Hands and eyes → *Part:* Backrest (posts, upholstery)  
   *Hint:* Barty: “Keep the chest — and put his little dragon nephew on his lap too!”  
   *After the step:* The weight limit covers the rider and everything hanging on the wheelchair.  
   *If wrong:* The chest is removed by hand. And the wheelchair never carries passengers.
3. Find the weight limit on the wheelchair's label and compare it with Gorynych's weight.  
   *Tool:* Hands and eyes → *Part:* Frame (also accepted: Backrest (posts, upholstery), Battery, Joystick (control box))  
   *Mini-game:* meter  
   *After the step:* Every wheelchair has its own weight limit. It's on the serial number label and in the specifications table.
4. Inflate the drive tires to the pressure printed on the tire.  
   *Tool:* Pump → *Part:* Tire (also accepted: Valve)  
   *Mini-game:* pump  
   *After the step:* Soft tires put more load on the motors.
5. Push the battery harness plugs in until they click.  
   *Tool:* Hands and eyes → *Part:* Battery (also accepted: Main circuit breaker, Joystick (control box))  
   *After the step:* A loose connector can also cut the power.
6. Wait about a minute and press the main circuit breaker button.  
   *Tool:* Hands and eyes → *Part:* Main circuit breaker  
   *After the step:* The breaker needs to “rest” for about a minute. If it trips again and again — take it to Pride service.
7. Switch the joystick on with its power button and look at the battery indicator.  
   *Tool:* Hands and eyes → *Part:* Joystick (control box) (also accepted: Joystick knob (stick))  
   *After the step:* The indicator is on — power is back.

**Test:** Without the chest, Gorynych drives uphill to the castle without stopping. All three heads are happy.  
**What you learn:** The Jazzy 614 main circuit breaker trips on overload and protects the motors and electronics. Wait a minute, press the button, switch on the joystick; if it trips again and again — take it to service. The Jazzy 614 weight limit is 136 kg, and it includes everything hanging on the wheelchair. No passengers.  
**Client says:** Go: “Hooray, let's go!” Ry: “Well, fine, thank you, I suppose.” Nych: “Wake me up at the castle.”  

---

### 22. The scooter blinks and won't go — Variant 1/3
- **Client:** Snowman  
- **Wheelchair:** Pride Victory 10 (mobility scooter)  
- **Symptom:** The Snowman turns the key and the scooter doesn't budge: only a light on the console blinks. It's one night until the tree lighting in the square.

**Inspection clues (what the player sees)**

- *Status light* — Status light: blinks in series — six flashes, a pause, six again.
- *Throttle lever* — Throttle lever: a loop from the pouch of spare carrots hangs on it. The lever is pushed a little and doesn't return to center.
- *Key and speed dial* — The key is turned, the power is on. The speed dial is set to the hare: that's the fastest speed.
- *Freewheel lever* — Freewheel lever at the back: pulled back, drive and brake are engaged.
- *Charging socket* — Charging socket: empty. The charger is in the basket, in a dry bag.
- *Battery meter* — Battery meter: lit all the way up to green.
- *Main circuit breaker* — Circuit breaker at the back: the button is in, it hasn't tripped.
- *Backrest (posts, upholstery)* — Backrest: intact, and the seat itself is latched.

**Diagnosis options**

- ✅ (correct) The throttle lever was pushed when the key was turned on
- ❌ Dead battery — A low battery gives one or two flashes, and our meter is lit up to green.
- ❌ The scooter is in freewheel — That would be a different count: five flashes. And the lever at the back is where it should be.
- ❌ The electronics burned out, it needs a new console — Count the flashes first: the code names the cause, and it can often be cleared without any parts.

**Repair steps**

1. Count the flashes of the light and find that number in the manual's table.  
   *Tool:* Hands and eyes → *Part:* Status light  
   *Mini-game:* meter  
   *After the step:* Count from pause to pause. The number of flashes is the code: it names the cause.
2. Take the pouch loop off the throttle lever.  
   *Tool:* Hands and eyes → *Part:* Throttle lever  
   *Hint:* Barty: “Tie the lever down tight, and it'll drive itself!” — no: when you let go, the lever has to return to center. That is the brake.  
   *After the step:* Nothing gets hung on a scooter's tiller: the weight throws off the steering.
3. Let go of the lever and watch: it returns to center by itself.  
   *Tool:* Hands and eyes → *Part:* Throttle lever  
   *After the step:* Center means “stop.”
4. Turn the key to “off.”  
   *Tool:* Hands and eyes → *Part:* Key and speed dial  
   *After the step:* Do this only when the scooter is standing still. Don't touch the key while driving: the scooter will stop dead.
5. Turn the key on again.  
   *Tool:* Hands and eyes → *Part:* Key and speed dial  
   *After the step:* That's the only way to clear the code: remove the cause, turn off, turn on.
6. Check the light: it's steady, not blinking.  
   *Tool:* Hands and eyes → *Part:* Status light  
   *After the step:* A steady light means the scooter is on and there are no errors.
7. Hang the pouch on the backrest so nothing touches the tiller.  
   *Tool:* Hands and eyes → *Part:* Backrest (posts, upholstery)  
   *After the step:* The pouch is light, it belongs here. The basket takes no more than 6.8 kg.
8. Set the speed dial to the tortoise.  
   *Tool:* Hands and eyes → *Part:* Key and speed dial  
   *After the step:* The tortoise is the slowest speed, the hare is the fastest. Start with the tortoise.
9. Press the lever gently: the scooter goes. Let go: it brakes by itself.  
   *Tool:* Hands and eyes → *Part:* Throttle lever  
   *After the step:* The released lever went back to center, and the brake came on.

**Test:** The light is steady. The Snowman drives around the workshop and lets go of the lever: the scooter stops by itself. Only one small puddle on the floor.  
**What you learn:** The Victory 10 talks in flashes: 1–2 — charge the batteries, 3 — the charger is plugged in or the voltage is too high, 5 — it's in freewheel, 6 — the throttle lever isn't centered. Clear the cause, turn the key off and on again: the scooter won't go until you do.  
**Client says:** Snowman: “Six flashes, one loop, and off we go. Come by the tree: I'll be there until the thaw.”  

---

### 22. The scooter blinks and won't go — Variant 2/3
- **Client:** Snowman  
- **Wheelchair:** Pride Victory 10 (mobility scooter)  
- **Symptom:** The Snowman turns the key and the scooter doesn't budge: only a light on the console blinks. It's one night until the tree lighting in the square.

**Inspection clues (what the player sees)**

- *Status light* — Status light: blinks in series — five flashes, a pause, five again.
- *Throttle lever* — Throttle lever: free, returns to center by itself.
- *Key and speed dial* — The key is turned, the power is on. The speed dial is set to the hare: that's the fastest speed.
- *Freewheel lever* — Freewheel lever at the back: pushed forward. The scooter rolls by hand, the brake doesn't hold.
- *Charging socket* — Charging socket: empty. The charger is in the basket, in a dry bag.
- *Battery meter* — Battery meter: lit all the way up to green.
- *Main circuit breaker* — Circuit breaker at the back: the button is in, it hasn't tripped.
- *Backrest (posts, upholstery)* — Backrest: intact. The pouch of carrots hangs on it and doesn't touch the tiller.

**Diagnosis options**

- ✅ (correct) The scooter was pushed under a roof by hand and left in freewheel
- ❌ The throttle lever was pushed when the key was turned on — That would be a different count: six flashes. And the throttle lever is centered.
- ❌ Dead battery — A low battery gives one or two flashes, and our meter is lit up to green.
- ❌ The motor failed — The motor is fine: it was simply disengaged with the lever so the scooter could be pushed by hand.

**Repair steps**

1. Count the flashes of the light and find that number in the manual's table.  
   *Tool:* Hands and eyes → *Part:* Status light  
   *Mini-game:* meter  
   *After the step:* Count from pause to pause. The number of flashes is the code: it names the cause.
2. Take the key out of the switch.  
   *Tool:* Hands and eyes → *Part:* Key and speed dial  
   *After the step:* Touch the freewheel lever only when the key is out.
3. Stand beside the scooter and pull the freewheel lever back.  
   *Tool:* Hands and eyes → *Part:* Freewheel lever  
   *Hint:* Barty: “Sit down and reach for it, it's quicker!” — no: in freewheel the scooter can roll away with you on it.  
   *After the step:* Always stand to the side: while the lever is forward, there's no brake.
4. Push the scooter by hand: it doesn't roll.  
   *Tool:* Hands and eyes → *Part:* Freewheel lever  
   *After the step:* Drive and brake are engaged again.
5. Put the key in and turn the scooter on.  
   *Tool:* Hands and eyes → *Part:* Key and speed dial  
   *After the step:* That's the only way to clear the code: remove the cause, turn off, turn on.
6. Check the light: it's steady, not blinking.  
   *Tool:* Hands and eyes → *Part:* Status light  
   *After the step:* A steady light means the scooter is on and there are no errors.
7. Set the speed dial to the tortoise.  
   *Tool:* Hands and eyes → *Part:* Key and speed dial  
   *After the step:* The tortoise is the slowest speed, the hare is the fastest. Start with the tortoise.
8. Press the lever gently: the scooter goes. Let go: it brakes by itself.  
   *Tool:* Hands and eyes → *Part:* Throttle lever  
   *After the step:* The released lever went back to center, and the brake came on.

**Test:** The light is steady. The Snowman drives around the workshop and lets go of the lever: the scooter stops by itself. Only one small puddle on the floor.  
**What you learn:** The Victory 10 talks in flashes: 1–2 — charge the batteries, 3 — the charger is plugged in or the voltage is too high, 5 — it's in freewheel, 6 — the throttle lever isn't centered. Clear the cause, turn the key off and on again: the scooter won't go until you do.  
**Client says:** Snowman: “Five flashes, one lever, and off we go. Come by the tree: I'll be there until the thaw.”  

---

### 22. The scooter blinks and won't go — Variant 3/3
- **Client:** Snowman  
- **Wheelchair:** Pride Victory 10 (mobility scooter)  
- **Symptom:** The Snowman turns the key and the scooter doesn't budge: only a light on the console blinks. It's one night until the tree lighting in the square.

**Inspection clues (what the player sees)**

- *Status light* — Status light: blinks in series — three flashes, a pause, three again.
- *Throttle lever* — Throttle lever: free, returns to center by itself.
- *Key and speed dial* — The key is turned, the power is on. The speed dial is set to the hare: that's the fastest speed.
- *Freewheel lever* — Freewheel lever at the back: pulled back, drive and brake are engaged.
- *Charging socket* — Charging socket: there's a plug in it. The charger was unplugged from the wall but not from the scooter, and it's been riding in the basket.
- *Battery meter* — Battery meter: not a single light is on.
- *Main circuit breaker* — Circuit breaker at the back: the button is in, it hasn't tripped.
- *Backrest (posts, upholstery)* — Backrest: intact. The pouch of carrots hangs on it and doesn't touch the tiller.

**Diagnosis options**

- ✅ (correct) The charger is still plugged into the scooter
- ❌ Dead battery — A low battery gives one or two flashes. And the meter is dark because the charger is plugged in.
- ❌ The scooter is in freewheel — That would be a different count: five flashes. And the lever at the back is where it should be.
- ❌ The electronics burned out, it needs a new console — Count the flashes first: the code names the cause, and it can often be cleared without any parts.

**Repair steps**

1. Count the flashes of the light and find that number in the manual's table.  
   *Tool:* Hands and eyes → *Part:* Status light  
   *Mini-game:* meter  
   *After the step:* Count from pause to pause. The number of flashes is the code: it names the cause.
2. Pull the charger plug out of the charging socket.  
   *Tool:* Hands and eyes → *Part:* Charging socket  
   *Hint:* Barty: “Leave it in: we'll drive and charge at the same time!” — no: with the charger plugged in, the scooter won't move an inch.  
   *After the step:* While the charger is plugged in, the scooter won't go: that way it can't rip the cord.
3. Turn the key to “off.”  
   *Tool:* Hands and eyes → *Part:* Key and speed dial  
   *After the step:* Do this only when the scooter is standing still. Don't touch the key while driving: the scooter will stop dead.
4. Wipe around the charging socket with a dry cloth and let it dry: it's been dripped on.  
   *Tool:* Cloth → *Part:* Charging socket  
   *After the step:* If the console gets wet, don't turn the scooter on until it has dried completely. And a snowman shouldn't stand by the stove.
5. Turn the key on again.  
   *Tool:* Hands and eyes → *Part:* Key and speed dial  
   *After the step:* That's the only way to clear the code: remove the cause, turn off, turn on.
6. Check the light: it's steady, not blinking.  
   *Tool:* Hands and eyes → *Part:* Status light  
   *After the step:* A steady light means the scooter is on and there are no errors.
7. Set the speed dial to the tortoise.  
   *Tool:* Hands and eyes → *Part:* Key and speed dial  
   *After the step:* The tortoise is the slowest speed, the hare is the fastest. Start with the tortoise.
8. Press the lever gently: the scooter goes. Let go: it brakes by itself.  
   *Tool:* Hands and eyes → *Part:* Throttle lever  
   *After the step:* The released lever went back to center, and the brake came on.

**Test:** The light is steady. The Snowman drives around the workshop and lets go of the lever: the scooter stops by itself. Only one small puddle on the floor.  
**What you learn:** The Victory 10 talks in flashes: 1–2 — charge the batteries, 3 — the charger is plugged in or the voltage is too high, 5 — it's in freewheel, 6 — the throttle lever isn't centered. Clear the cause, turn the key off and on again: the scooter won't go until you do.  
**Client says:** Snowman: “Three flashes, one forgotten plug, and off we go. Come by the tree: I'll be there until the thaw.”  

---

### 23. The wheelchair pulls to the left
- **Client:** Thorvald the Reindeer  
- **Wheelchair:** Wolturnus Amasis Skiing (sports, for ski poles)  
- **Symptom:** Thorvald pushes off with his poles on a straight road, and the wheelchair turns left on its own. He isn't touching the steering.

**Inspection clues (what the player sees)**

- *Track control handle* — Track control handle: pushed in, that's the “straight” position. But the front wheel still points left.
- *Spring bolts* — Spring bolts: the “straight” bolt has backed out, there's a fresh shiny strip on the thread. The “turn” bolt is in place.
- *Tire* — Rear tires: firm and equally inflated, over 3.5 bar.
- *Front wheel* — Front wheel: spins freely, the fork doesn't rub on anything, the axle is tight.
- *Rear wheel* — Rear wheels: sit straight, the mounting nuts are tight.
- *Hand brake* — Brake: grabs and releases, doesn't rub the rim.
- *Frame* — Frame: intact, straight, no cracks.

**Diagnosis options**

- ✅ (correct) The “straight” setting of the track control handle has slipped
- ❌ The left tire has gone soft — That really does pull a wheelchair sideways, but both tires are equally inflated.
- ❌ The front fork is bent — The wheel spins freely and the fork is intact. The track control handle is what sets the wheel's angle.
- ❌ Thorvald pushes harder with his right pole — We checked without him: the empty wheelchair, rolled along a straight line, pulls too.

**Repair steps**

1. Roll the empty wheelchair along a straight line on the floor.  
   *Tool:* Hands and eyes → *Part:* Frame  
   *After the step:* It pulls even without the rider, so the problem is in the wheelchair.
2. Compare the pressure in both rear tires.  
   *Tool:* Pressure gauge → *Part:* Tire (also accepted: Rear wheel)  
   *After the step:* At least 3.5 bar; the maximum is on the sidewall.
3. Push the track control handle all the way in.  
   *Tool:* Hands and eyes → *Part:* Track control handle  
   *After the step:* Handle in means “straight.” That's the position it's adjusted in.
4. Turn the “straight” spring bolt until the front wheel points straight ahead.  
   *Tool:* Hex key (Allen wrench) → *Part:* Spring bolts  
   *Mini-game:* gap  
   *After the step:* A 5 mm hex key. This bolt is only for “straight.”
5. Roll it again: it goes straight.  
   *Tool:* Hands and eyes → *Part:* Frame  
   *After the step:* Check it on the same line, again without the rider.
6. Push the handle out: the wheelchair follows a curve on its own.  
   *Tool:* Hands and eyes → *Part:* Track control handle  
   *After the step:* His hands are busy with the poles, so the handle holds the curve.
7. Set the turning angle with the second bolt.  
   *Tool:* Hex key (Allen wrench) → *Part:* Spring bolts  
   *After the step:* After adjusting, secure the thread with medium-strength threadlocker.
8. Press the brake and let go.  
   *Tool:* Hands and eyes → *Part:* Hand brake  
   *Hint:* Barty: “Brakes were invented by cowards!” — no: brakes were invented by the ones who got there.  
   *After the step:* The brake is checked every day, before setting off.

**Test:** Thorvald pushes off with his poles and follows the line exactly. He pushed the handle out, and the wheelchair settled into the curve by itself.  
**What you learn:** A ski-pole wheelchair is a cousin of the racing wheelchair, but you sit higher and there are no pushrims: you push with poles. Track control handle in: you go straight. Out: the wheelchair holds the stadium curve by itself.  
**Client says:** Thorvald: “Straight! It goes straight! Now the Earth is round only where it's supposed to be.”  

---

### 24. Knees slide forward when standing up
- **Client:** Nutcracker  
- **Wheelchair:** Levo C3 (power standing wheelchair)  
- **Symptom:** The Nutcracker presses “stand up,” and halfway there his knees go forward and his body tips. He sat right back down and came to us.

**Inspection clues (what the player sees)**

- *Knee support* — Knee support: sits crooked, and the catch sticks out — it never dropped into its hole.
- *Knee pads* — Knee pads: intact, but pushed over to one side.
- *Chest belt* — Chest belt: intact, but unbuckled and thrown behind the backrest.
- *Motor lever* — Motor lever: set to ON, catch engaged, the motors hold the wheelchair.
- *Joystick (control box)* — Joystick: turns on, no errors, batteries full.
- *Footrest* — Footrests: level, feet fully supported.

**Diagnosis options**

- ✅ (correct) The knee support isn't latched and the belt isn't fastened
- ❌ The lift motor is getting weak — The seat rises evenly, with no jerks, and there are no errors on the joystick.
- ❌ The wheelchair is in freewheel — The motor lever is set to ON. But it's the right thing to check: never stand up in freewheel.
- ❌ He should stand up faster, in one quick move — The other way around: knee support and belt first, then a smooth rise.

**Repair steps**

1. Put the wheelchair on a level, firm floor and lower the seat all the way.  
   *Tool:* Hands and eyes → *Part:* Joystick (control box)  
   *Mini-game:* meter  
   *After the step:* When the wheelchair lifts a person, it's taller and easier to tip over.
2. Check the motor lever: ON, catch engaged.  
   *Tool:* Hands and eyes → *Part:* Motor lever  
   *After the step:* With the lever at ON, the motors hold the wheelchair. In freewheel it would roll out from under him.
3. Pull the catch and bring the support up to the knees.  
   *Tool:* Hands and eyes → *Part:* Knee support  
   *After the step:* The support keeps the knees from going forward while the legs straighten.
4. Let go of the catch and rock the support: it holds.  
   *Tool:* Hands and eyes → *Part:* Knee support  
   *Hint:* Barty: “It sticks out a little, good enough!” — no: if the catch sticks out, the support will open halfway up.  
   *After the step:* The catch dropped into its hole: the support is locked.
5. Loosen the four screws, set the pads to the width of the knees and tighten them again.  
   *Tool:* Hex key (Allen wrench) → *Part:* Knee pads (also accepted: Knee support)  
   *After the step:* Each pad sits right in front of its own knee.
6. Run the belt around the backrest posts and fasten the buckle on the chest.  
   *Tool:* Hands and eyes → *Part:* Chest belt  
   *After the step:* The belt holds the torso while standing up and on the move. It won't protect you in a crash.
7. Snug the belt up: firm, but not tight.  
   *Tool:* Hands and eyes → *Part:* Chest belt  
   *After the step:* He breathes freely and doesn't lean over: just right.
8. Turn on the lift and ease the joystick forward.  
   *Tool:* Hands and eyes → *Part:* Joystick (control box)  
   *After the step:* Joystick forward goes up, back goes down.
9. Lower him again: joystick back.  
   *Tool:* Hands and eyes → *Part:* Joystick (control box)  
   *After the step:* You can drive standing up too: at half the speed and only on level ground.

**Test:** The Nutcracker rises smoothly: knees in place, back straight. He salutes and doesn't sway once.  
**What you learn:** The Levo C3 lifts a person to standing and can drive that way, only at half the speed. Before every rise: a level, firm floor, the knee support latched, the chest belt fastened. It's better to stand up with someone nearby.  
**Client says:** Nutcracker: “I'm standing! I've taken up my post, and the tree is under guard. A nut for you, already shelled.”  

---

### 25. A wheel is creeping off — Variant 1/2
- **Client:** Snowflake  
- **Wheelchair:** Motion Composites APEX (active, rigid frame)  
- **Symptom:** Snowflake took the wheels off to bring the wheelchair to the hill on a sled, then put them back on. Now the right wheel wobbles and creeps outward.

**Inspection clues (what the player sees)**

- *Right axle* — Right axle button: stuck halfway in, it hasn't popped out all the way.
- *Left axle* — Left axle: the button is fully out, the wheel sits tight.
- *Frame bushing* — Frame bushing: packed snow and a crust of ice inside.
- *Locking balls* — Locking balls at the end of the axle: intact and springy, but they haven't come out of the bushing.
- *Spokes* — Spokes: evenly tight.
- *Tire* — Tire: inflated, intact.
- *Frame* — Frame: intact. There's a snowdrift on the seat, but that's not a fault.
- *Rear wheel* — Right wheel: wobbles and has crept outward. The rim is true.

**Diagnosis options**

- ✅ (correct) The axle didn't lock: ice in the bushing is in the way
- ❌ The axle is broken and has to be replaced — The button springs back, the balls move: the axle is fine. Something is keeping it from going in.
- ❌ The spokes have come loose — The spokes are evenly tight. It's the whole wheel that wobbles, along with the axle.
- ❌ She was riding too wildly — She was riding wildly, that's true. But a properly secured wheel doesn't come off because of that.

**Repair steps**

1. Raise this side of the frame onto a stand: no load on the wheel.  
   *Tool:* Hands and eyes → *Part:* Frame  
   *After the step:* The wheel must not be holding the wheelchair up: you can't pull an axle out under load.
2. Press the button in the center of the wheel and take the wheel off.  
   *Tool:* Hands and eyes → *Part:* Right axle (also accepted: Rear wheel)  
   *After the step:* The button pulls the balls in, and the axle slides out of the frame.
3. Clean the snow and ice out of the bushing.  
   *Tool:* Brush/tweezers → *Part:* Frame bushing  
   *Hint:* Barty: “Splash some boiling water in, it'll melt!” — no: the water stays inside and freezes again.  
   *After the step:* Snow, sand, hair: any little thing in the bushing keeps the axle from going all the way in.
4. Wipe the bushing and the axle dry.  
   *Tool:* Cloth → *Part:* Frame bushing (also accepted: Locking balls, Right axle)  
   *After the step:* A dry axle won't freeze in place in the cold.
5. Press and release the button: the balls go in and come out.  
   *Tool:* Hands and eyes → *Part:* Right axle (also accepted: Locking balls)  
   *After the step:* They move easily, so the axle is fine and there's no need to replace it.
6. Hold the button in, push the axle in all the way, then let go.  
   *Tool:* Hands and eyes → *Part:* Right axle (also accepted: Rear wheel)  
   *After the step:* If the button isn't pressed, the balls will hit the edge of the bushing.
7. Check: the button is fully out and the balls are out past the bushing.  
   *Tool:* Hands and eyes → *Part:* Frame bushing (also accepted: Locking balls, Right axle)  
   *Mini-game:* meter  
   *After the step:* Past the bushing the balls spread out and keep the axle from sliding back out.
8. Pull the wheel toward you: it doesn't come off.  
   *Tool:* Hands and eyes → *Part:* Rear wheel (also accepted: Right axle)  
   *After the step:* The simplest check, and the most honest one.
9. Check the other wheel the same way.  
   *Tool:* Hands and eyes → *Part:* Rear wheel (also accepted: Left axle)  
   *After the step:* Both wheels came off, so both get checked.

**Test:** Snowflake rolls along the path, spins around by a snowdrift and roars with laughter. Both wheels are in place.  
**What you learn:** The axle is locked when the button in the center of the wheel has popped out all the way and the locking balls are out past the bushing. The last check is to pull the wheel toward you. Do this before every ride.  
**Client says:** Snowflake: “Hooray! Now my wheels go with me, not away from me. Look out the window: that snow is for you.”  

---

### 25. A wheel is creeping off — Variant 2/2
- **Client:** Snowflake  
- **Wheelchair:** Motion Composites APEX (active, rigid frame)  
- **Symptom:** Snowflake took the wheels off to bring the wheelchair to the hill on a sled, then put them back on. Now the right wheel wobbles and creeps outward.

**Inspection clues (what the player sees)**

- *Right axle* — Right axle button: not fully out. There are fresh wrench marks on the nut behind the button.
- *Left axle* — Left axle: the button is fully out, the wheel sits tight.
- *Frame bushing* — Frame bushing: clean and dry.
- *Locking balls* — Locking balls at the end of the axle: intact and springy, but they don't reach the edge of the bushing.
- *Spokes* — Spokes: evenly tight.
- *Tire* — Tire: inflated, intact.
- *Frame* — Frame: intact. There's a snowdrift on the seat, but that's not a fault.
- *Rear wheel* — Right wheel: wobbles and has crept outward. The rim is true.

**Diagnosis options**

- ✅ (correct) The axle is adjusted too short
- ❌ There's ice in the bushing — The bushing is clean and dry. The axle goes in all the way, but the balls don't reach the edge.
- ❌ The axle is broken and has to be replaced — The button springs back, the balls move: the axle is fine. It just isn't long enough.
- ❌ The spokes have come loose — The spokes are evenly tight. It's the whole wheel that wobbles, along with the axle.

**Repair steps**

1. Raise this side of the frame onto a stand: no load on the wheel.  
   *Tool:* Hands and eyes → *Part:* Frame  
   *After the step:* The wheel must not be holding the wheelchair up: you can't pull an axle out under load.
2. Press the button in the center of the wheel and take the wheel off.  
   *Tool:* Hands and eyes → *Part:* Right axle (also accepted: Rear wheel)  
   *After the step:* The button pulls the balls in, and the axle slides out of the frame.
3. Look into the bushing: it's clean, nothing in the way.  
   *Tool:* Hands and eyes → *Part:* Frame bushing  
   *After the step:* Look for dirt and ice first. If it's clean, the axle length is the problem.
4. Hold the axle near the balls with an 11 mm wrench, and turn the nut behind the button with a 19 mm wrench: the axle gets longer.  
   *Tool:* Crescent wrench → *Part:* Right axle (also accepted: Locking balls)  
   *Hint:* Barty: “Put a thicker washer behind the wheel!” — no: then the balls would sit even deeper in the bushing. Axle length is set with the nut.  
   *After the step:* One wrench holds, the other turns.
5. Hold the button in, push the axle in all the way, then let go.  
   *Tool:* Hands and eyes → *Part:* Right axle (also accepted: Rear wheel)  
   *After the step:* If the button isn't pressed, the balls will hit the edge of the bushing.
6. Check: the button is fully out and the balls are out past the bushing.  
   *Tool:* Hands and eyes → *Part:* Frame bushing (also accepted: Locking balls, Right axle)  
   *Mini-game:* meter  
   *After the step:* Past the bushing the balls spread out and keep the axle from sliding back out.
7. Pull the wheel toward you: it doesn't come off.  
   *Tool:* Hands and eyes → *Part:* Rear wheel (also accepted: Right axle)  
   *After the step:* The simplest check, and the most honest one.
8. Check the other wheel the same way.  
   *Tool:* Hands and eyes → *Part:* Rear wheel (also accepted: Left axle)  
   *After the step:* Both wheels came off, so both get checked.

**Test:** Snowflake rolls along the path, spins around by a snowdrift and roars with laughter. Both wheels are in place.  
**What you learn:** The axle is locked when the button in the center of the wheel has popped out all the way and the locking balls are out past the bushing. The last check is to pull the wheel toward you. Do this before every ride.  
**Client says:** Snowflake: “Hooray! Now my wheels go with me, not away from me. Look out the window: that snow is for you.”  

---

### 26. Somebody chewed the belt
- **Client:** Dereza the Goat  
- **Wheelchair:** Bounder (rear-wheel drive, off-road tires)  
- **Symptom:** The chest belt hangs loose, and Dereza gets thrown forward on bumps. The strap is chewed halfway through. By whom, Dereza has no idea.

**Inspection clues (what the player sees)**

- *Chest belt* — Strap: frayed on the left, hanging by a few threads. Tooth marks.
- *Seam at the mount* — Seam at the mount: the threads are coming out.
- *Velcro* — Velcro: clean, holds firmly.
- *Clamps on the backrest* — Clamps on the backrest posts: snug, screws tight.
- *Lap belt* — Lap belt: intact, buckled, holds the pelvis.
- *Tire* — Tires: toothy and intact. Here the teeth are where they belong.
- *Backrest (posts, upholstery)* — Backrest: posts straight, upholstery intact. So far.
- *Flip-up armrest* — Armrests: flip up and lock. Not nibbled.

**Diagnosis options**

- ✅ (correct) The belt is worn out: it gets replaced as a whole
- ❌ Sew the strap up with strong thread — Safety depends on this belt: you must not repair or alter it yourself.
- ❌ The Velcro doesn't hold — The Velcro is clean and holds. It's the strap that failed.
- ❌ Take the chest belt off, the lap belt is enough — The lap belt holds the pelvis, but on bumps she's thrown forward. She needs both.

**Repair steps**

1. Unfasten the chest belt: we're done using it.  
   *Tool:* Hands and eyes → *Part:* Chest belt (also accepted: Velcro)  
   *After the step:* If any one thing is worn (strap, seam or fastener), the belt is no longer fit for use.
2. Mark the height of the clamps.  
   *Tool:* Pencil → *Part:* Backrest (posts, upholstery) (also accepted: Clamps on the backrest)  
   *After the step:* The belt must sit neither too high nor too low. The old height was already fitted to her.
3. Undo the clamp screws and take the old belt off.  
   *Tool:* Hex key (Allen wrench) → *Part:* Clamps on the backrest  
   *After the step:* The old belt goes in the trash. The kind with a lid.
4. Thread the new belt's straps into the mounts.  
   *Tool:* Hands and eyes → *Part:* Chest belt  
   *Hint:* Barty: “Tie the old one in a sailor's knot and be done with it!” — no: a belt like this isn't repaired, it's replaced.  
   *After the step:* The straps aren't twisted, and left matches right.
5. Put the clamps back on the marks and tighten the screws.  
   *Tool:* Hex key (Allen wrench) → *Part:* Clamps on the backrest  
   *After the step:* Belts are fitted by a trained technician. Today that's you, following the instructions.
6. Check the lap belt: fastened and holding the pelvis. It always goes first.  
   *Tool:* Hands and eyes → *Part:* Lap belt  
   *After the step:* Without the lap belt you can slide down, and the chest belt ends up at your neck.
7. Close the Velcro on the chest belt and snug it up: firm, but with room to breathe.  
   *Tool:* Hands and eyes → *Part:* Chest belt (also accepted: Velcro)  
   *Mini-game:* gap  
   *After the step:* Now it holds, and she breathes freely.
8. Ask Dereza to lean forward and to each side: the belt holds.  
   *Tool:* Hands and eyes → *Part:* Chest belt  
   *After the step:* That's how the fit is checked: the torso is held and the person is comfortable.
9. Check that the belt doesn't rub or catch on the armrests.  
   *Tool:* Hands and eyes → *Part:* Flip-up armrest (also accepted: Chest belt)  
   *After the step:* The strap should adjust smoothly. If the belt rubs, catches or sits too high or too low, the mount gets moved.

**Test:** Dereza bounces over the bumps and sits up straight. Both belts are intact. We checked twice.  
**What you learn:** A chest belt is worn only together with a lap belt, otherwise you can slide down. If the strap, a seam or a fastener is worn, you stop using the belt and replace it instead of sewing it up.  
**Client says:** Dereza: “I declare the year open! Strong belts to everyone. And I didn't eat it. Write that down.”  

---

### 27. The wheelchair eats tires — Variant 1/3
- **Client:** Koschei the Deathless  
- **Wheelchair:** RGK All Court (basketball)  
- **Symptom:** Koschei sprints from hoop to hoop, but halfway there the wheelchair stops, as if something were holding it back. The new tires wore out in a month. The final is tonight.

**Inspection clues (what the player sees)**

- *Rear wheel* — Rear wheels: wider apart at the bottom than at the top, and on a sports wheelchair that's how it should be. But at the front they are farther apart than at the back.
- *Axle sleeve* — Right axle sleeve: the nut comes loose with your fingers, and the sleeve under it has turned. On the left everything is tight.
- *Tire* — Tires: inflated the same, up to the number on the sidewall. The rubber is worn at a slant, as if someone had taken a file to it.
- *Bearing* — Bearings: a lifted wheel spins easily, quietly and for a long time.
- *Caster (front)* — Front casters: clean, they spin freely, the forks are intact.
- *Anti-tipper* — Rear anti-tip casters: they spin and don't catch on anything.

**Diagnosis options**

- ✅ (correct) The axle sleeve has turned: the wheels are toed out
- ❌ The tires are underinflated — The gauge showed the number from the sidewall, the same in both.
- ❌ The bearings are worn out — In the air the wheel spins easily and quietly. It drags only when it's on the floor.
- ❌ The wheels lean in and need to be set upright — The A-frame lean is there for the game: with it the wheelchair is steadier and quicker to turn. The lean is fine.

**Repair steps**

1. Check the pressure in both tires: if it differs, the measurement will fool you.  
   *Tool:* Pressure gauge → *Part:* Tire  
   *After the step:* Both the same, so you can trust the measurement. Pressure is checked once a week.
2. Mark the axle height on the tires, front and back.  
   *Tool:* Pencil → *Part:* Tire  
   *After the step:* Take the height from the floor to the center of the axle: on leaning wheels the gap is different higher up and lower down. The wheels are chocked: the locks throw off the reading.
3. Measure between the marks at the front, then at the back: the front is 12 mm wider.  
   *Tool:* Tape measure → *Part:* Rear wheel  
   *After the step:* Wider at the front than at the back means toes out. Wheels like that don't roll, they scrape the floor.
4. Hold the sleeve with one wrench and loosen the nut with another.  
   *Tool:* Crescent wrench → *Part:* Axle sleeve  
   *After the step:* The nut takes a 1 1/8 inch wrench, the sleeve is held with a 5/8 inch wrench.
5. Turn the top of the sleeve slightly forward.  
   *Tool:* Crescent wrench → *Part:* Axle sleeve  
   *Mini-game:* gap  
   *After the step:* The axle sits in the sleeve at an angle. Turn the sleeve, and the wheel turns its toe.
6. Measure again: front and back are the same.  
   *Tool:* Tape measure → *Part:* Rear wheel  
   *After the step:* If they match, both wheels point straight ahead.
7. Tighten the nut, and hold the sleeve so it doesn't turn.  
   *Tool:* Crescent wrench → *Part:* Axle sleeve  
   *Hint:* Barty: “The second wrench is extra, one will do!” — no: the sleeve will turn along with the nut, and you'll have to measure all over again.  
   *After the step:* A loose sleeve damages the plate it sits in.
8. Measure once more: tightening could have shifted everything.  
   *Tool:* Tape measure → *Part:* Rear wheel  
   *After the step:* Still the same after tightening. Now it's done.
9. Push the empty wheelchair: it rolls straight and far.  
   *Tool:* Hands and eyes → *Part:* Rear wheel  
   *After the step:* It's pushed with nobody in it: that shows where the wheelchair goes on its own.

**Test:** New tires are on. One push, and the wheelchair rolls across the whole workshop, straight and quiet. Koschei sinks a ball in the bucket on the move.  
**What you learn:** On a sports wheelchair the wheels lean in at the top like an A-frame: that makes it steadier and quicker to turn. But both wheels must point straight ahead. If the gap between them is wider or narrower at the front than at the back, the wheelchair brakes itself. Check the axle sleeves every six months and the tire pressure once a week. Replace worn tires before riding.  
**Client says:** Koschei: “I put my needle to good use long ago: I pump up basketballs with it. Come to the final. There's a seat for you, forever.”  

---

### 27. The wheelchair eats tires — Variant 2/3
- **Client:** Koschei the Deathless  
- **Wheelchair:** RGK All Court (basketball)  
- **Symptom:** Koschei sprints from hoop to hoop, but halfway there the wheelchair stops, as if something were holding it back. The new tires wore out in a month. The final is tonight.

**Inspection clues (what the player sees)**

- *Rear wheel* — Rear wheels: wider apart at the bottom than at the top, and on a sports wheelchair that's how it should be. But at the front they are closer together than at the back.
- *Axle sleeve* — Right axle sleeve: the nut comes loose with your fingers, and the sleeve under it has turned. On the left everything is tight.
- *Tire* — Tires: inflated the same, up to the number on the sidewall. The rubber is worn at a slant, as if someone had taken a file to it.
- *Bearing* — Bearings: a lifted wheel spins easily, quietly and for a long time.
- *Caster (front)* — Front casters: clean, they spin freely, the forks are intact.
- *Anti-tipper* — Rear anti-tip casters: they spin and don't catch on anything.

**Diagnosis options**

- ✅ (correct) The axle sleeve has turned: the wheels are toed in
- ❌ The tires are underinflated — The gauge showed the number from the sidewall, the same in both.
- ❌ The bearings are worn out — In the air the wheel spins easily and quietly. It drags only when it's on the floor.
- ❌ The wheels lean in and need to be set upright — The A-frame lean is there for the game: with it the wheelchair is steadier and quicker to turn. The lean is fine.

**Repair steps**

1. Check the pressure in both tires: if it differs, the measurement will fool you.  
   *Tool:* Pressure gauge → *Part:* Tire  
   *After the step:* Both the same, so you can trust the measurement. Pressure is checked once a week.
2. Mark the axle height on the tires, front and back.  
   *Tool:* Pencil → *Part:* Tire  
   *After the step:* Take the height from the floor to the center of the axle: on leaning wheels the gap is different higher up and lower down. The wheels are chocked: the locks throw off the reading.
3. Measure between the marks at the front, then at the back: the front is 12 mm narrower.  
   *Tool:* Tape measure → *Part:* Rear wheel  
   *After the step:* Narrower at the front than at the back means toes in. Wheels like that don't roll, they scrape the floor.
4. Hold the sleeve with one wrench and loosen the nut with another.  
   *Tool:* Crescent wrench → *Part:* Axle sleeve  
   *After the step:* The nut takes a 1 1/8 inch wrench, the sleeve is held with a 5/8 inch wrench.
5. Turn the top of the sleeve slightly backward.  
   *Tool:* Crescent wrench → *Part:* Axle sleeve  
   *Mini-game:* gap  
   *After the step:* The axle sits in the sleeve at an angle. Turn the sleeve, and the wheel turns its toe.
6. Measure again: front and back are the same.  
   *Tool:* Tape measure → *Part:* Rear wheel  
   *After the step:* If they match, both wheels point straight ahead.
7. Tighten the nut, and hold the sleeve so it doesn't turn.  
   *Tool:* Crescent wrench → *Part:* Axle sleeve  
   *Hint:* Barty: “The second wrench is extra, one will do!” — no: the sleeve will turn along with the nut, and you'll have to measure all over again.  
   *After the step:* A loose sleeve damages the plate it sits in.
8. Measure once more: tightening could have shifted everything.  
   *Tool:* Tape measure → *Part:* Rear wheel  
   *After the step:* Still the same after tightening. Now it's done.
9. Push the empty wheelchair: it rolls straight and far.  
   *Tool:* Hands and eyes → *Part:* Rear wheel  
   *After the step:* It's pushed with nobody in it: that shows where the wheelchair goes on its own.

**Test:** New tires are on. One push, and the wheelchair rolls across the whole workshop, straight and quiet. Koschei sinks a ball in the bucket on the move.  
**What you learn:** On a sports wheelchair the wheels lean in at the top like an A-frame: that makes it steadier and quicker to turn. But both wheels must point straight ahead. If the gap between them is wider or narrower at the front than at the back, the wheelchair brakes itself. Check the axle sleeves every six months and the tire pressure once a week. Replace worn tires before riding.  
**Client says:** Koschei: “I put my needle to good use long ago: I pump up basketballs with it. Come to the final. There's a seat for you, forever.”  

---

### 27. The wheelchair eats tires — Variant 3/3
- **Client:** Koschei the Deathless  
- **Wheelchair:** RGK All Court (basketball)  
- **Symptom:** Koschei sprints from hoop to hoop, but halfway there the wheelchair stops, as if something were holding it back. The new tires wore out in a month. The final is tonight.

**Inspection clues (what the player sees)**

- *Rear wheel* — Rear wheels: wider apart at the bottom than at the top, and on a sports wheelchair that's how it should be. But the gap at the front and the gap at the back don't match.
- *Axle sleeve* — Axle sleeves: the nuts are tight on both sides, nothing has turned.
- *Tire* — Tires: the left one is hard, the right one gives under a finger. Koschei pumped up every last ball and forgot about the tire.
- *Bearing* — Bearings: a lifted wheel spins easily, quietly and for a long time.
- *Caster (front)* — Front casters: clean, they spin freely, the forks are intact.
- *Anti-tipper* — Rear anti-tip casters: they spin and don't catch on anything.

**Diagnosis options**

- ✅ (correct) The right tire has less air than the left one
- ❌ The axle sleeve has turned — The nuts are tight on both sides, the sleeves are in place. Even out the pressure first, then measure.
- ❌ The bearings are worn out — In the air the wheel spins easily and quietly. It drags only when it's on the floor.
- ❌ The wheels lean in and need to be set upright — The A-frame lean is there for the game: with it the wheelchair is steadier and quicker to turn. The lean is fine.

**Repair steps**

1. Check the pressure in both tires: if it differs, the measurement will fool you.  
   *Tool:* Pressure gauge → *Part:* Tire  
   *After the step:* The left one matches the sidewall, the right one has half of that.
2. Pump the right tire up to the pressure printed on the sidewall.  
   *Tool:* Pump → *Part:* Tire (also accepted: Valve)  
   *Mini-game:* pump  
   *Hint:* Barty: “Better let some air out of the left one, and they'll be even!” — no: soft tires are harder to push, and they wear out faster.  
   *After the step:* A properly inflated tire rolls easier and lasts longer.
3. Mark the axle height on the tires, front and back.  
   *Tool:* Pencil → *Part:* Tire  
   *After the step:* Take the height from the floor to the center of the axle: on leaning wheels the gap is different higher up and lower down. The wheels are chocked: the locks throw off the reading.
4. Measure between the marks at the front, then at the back: the same.  
   *Tool:* Tape measure → *Part:* Rear wheel  
   *After the step:* On a soft tire the frame stood crooked, and that's why the measurement lied.
5. Check the nuts on both sleeves: tight.  
   *Tool:* Crescent wrench → *Part:* Axle sleeve  
   *After the step:* The sleeves haven't turned, so there's no need to turn them. But they are checked every six months.
6. Push the empty wheelchair: it rolls straight and far.  
   *Tool:* Hands and eyes → *Part:* Rear wheel  
   *After the step:* It's pushed with nobody in it: that shows where the wheelchair goes on its own.

**Test:** New tires are on. One push, and the wheelchair rolls across the whole workshop, straight and quiet. Koschei sinks a ball in the bucket on the move.  
**What you learn:** On a sports wheelchair the wheels lean in at the top like an A-frame: that makes it steadier and quicker to turn. But both wheels must point straight ahead. If the gap between them is wider or narrower at the front than at the back, the wheelchair brakes itself. Check the axle sleeves every six months and the tire pressure once a week. Replace worn tires before riding.  
**Client says:** Koschei: “I put my needle to good use long ago: I pump up basketballs with it. Come to the final. There's a seat for you, forever.”  

---

## Wheelwrights' Guild (technician level)

### G1. Truing a wobbly rim
- **Client:** Aelin the Elf  
- **Wheelchair:** Progeo Ego (active, rigid frame)  
- **Symptom:** Guild task: after the tournament, the rim of Aelin's rear wheel wobbles side to side. Correct the runout by the rules: measure before truing, turn nipples a little at a time.

**Repair steps**

1. Remove the rear wheel from the chair (quick-release axle button)  
   *Tool:* Hands and eyes  
   *After the step:* Press the button in the end of the axle — the wheel comes off whole, axle and all.
2. Mount the wheel in the truing stand  
   *Tool:* Hands and eyes  
   *Order: free; must come after:* 1  
   *Hint:* Barty: “A staaand! The lady master had one just like it. I thought it was a harp.”  
   *After the step:* The stand holds the axle rigidly — runout shows precisely.
3. Spin the wheel and find where the rim strays with the dial indicator  
   *Tool:* Dial indicator  
   *Order: free; must come after:* 2  
   *After the step:* The dial indicator shows where and which way the rim wobbles.
4. Measure spoke tension on both sides of the wobble zone with the tension meter  
   *Tool:* Tension meter  
   *Order: free; must come after:* 2  
   *After the step:* Numbers come before truing, or you won't know what you changed.
5. Correct the wobble: tighten spokes on the opposite flange in the runout zone  
   *Tool:* Spoke wrench  
   *Order: free; must come after:* 3, 4  
   *Value from the manual:* How far should you turn the nipples per pass? — ✅ No more than 1/4 turn — then recheck the runout; ❌ 2 full turns each — it'll true faster; ❌ Turn until it rings clearest  
   *After the step:* The rim pulls toward the flange whose spokes you tighten.
6. Spin the wheel again: runout should be within tolerance  
   *Tool:* Dial indicator  
   *Order: free; must come after:* 5  
   *After the step:* Tolerance is no more than 1–2 mm. Not there yet? Another 1/4-turn pass.
7. Compare neighboring spokes' tension with the tension meter  
   *Tool:* Tension meter  
   *Order: free; must come after:* 5  
   *After the step:* One overtightened spoke means a future wobble or a cracked rim.
8. Take the wheel out of the truing stand  
   *Tool:* Hands and eyes  
   *Order: free; must come after:* 6, 7  
   *After the step:* Runout within tolerance, tension even — the wheel is ready.
9. Put the wheel back on the chair (quick-release axle)  
   *Tool:* Hands and eyes  
   *Order: free; must come after:* 8  
   *Hint:* Barty: “Click! I love that sound. Means nothing fell off.”

**Test:** The wheel is back on the chair and spins true — in the stand the indicator needle barely twitched.  
**What you learn:** A rim is trued by dial indicator in small steps: no more than 1/4 nipple turn per pass; the rim moves toward the flange being tightened. Tension is checked with a tension meter; runout tolerance is 1–2 mm.  
**Client says:** Aelin: “A perfectly round wheel. The Guild will make a master of you, Martin.”  

---

### G2. Replacing a battery pair
- **Client:** Master Brenna  
- **Wheelchair:** Quantum Edge 4 (22NF / group 24 batteries)  
- **Symptom:** The Guild's exam wheelchair: the batteries are going on four years old and no longer hold a charge. Replace the PAIR by the rules. Brenna is watching. Closely.

**Repair steps**

1. Turn off the power at the joystick  
   *Tool:* Hands and eyes  
   **SAFETY step**  
   *Hint:* Brenna: “First rule of electrics: kill the power. Second: check that you killed it.”  
   *After the step:* Work only on a powered-down wheelchair.
2. Check that the freewheel levers are in drive mode  
   *Tool:* Hands and eyes  
   **SAFETY step**  
   *After the step:* Drive mode means the motor brakes are on: the chair won't roll while you're in the battery bay.
3. Remove the front cover by its release handles  
   *Tool:* Hands and eyes  
   *After the step:* No tools needed: the cover is held by latches.
4. Remove the rear shroud: turn the two yellow clips  
   *Tool:* Hands and eyes  
   *After the step:* Under the rear shroud: the battery tray with the main circuit breaker.
5. Open the battery compartment door  
   *Tool:* Hands and eyes  
   *Order: free; must come after:* 3, 4  
   *After the step:* Terminal bolts go in the magnetic tray later, not “somewhere on the workbench”.
6. Press the yellow button on the main circuit breaker — the batteries are disconnected from the system  
   *Tool:* Hands and eyes  
   *Order: free; must come after:* 4, 1  
   **SAFETY step**  
   *After the step:* On the Edge 4 the breaker doubles as the battery isolation switch: the circuit is open before a wrench touches the terminals.
7. Disconnect the NEGATIVE terminal — always first  
   *Tool:* Crescent wrench  
   *Order: free; must come after:* 1, 2, 5, 6  
   **SAFETY step**  
   *After the step:* Negative off. The wrench must never touch two terminals at once: that's a short circuit.
8. Disconnect the positive terminal  
   *Tool:* Crescent wrench  
   *Order: free; must come after:* 7
9. Take the old batteries out of the compartment  
   *Tool:* Hands and eyes  
   *Order: free; must come after:* 8  
   *Hint:* Barty: “Let me lift it! ...ah, right. Fine, you do it.”  
   *After the step:* Batteries are heavy: lift from a squat and keep them upright.
10. Fit a new pair from the Guild catalog  
   *Tool:* Hands and eyes  
   *Order: free; must come after:* 9  
   *Value from the manual:* Which battery pair are we fitting? — ✅ Two new 12 V AGMs — same capacity, type and age; ❌ One new + last year's of the same capacity (savings!); ❌ A new AGM + a new gel — they're both 12 V  
   *After the step:* Secure the new pair: a loose battery chafes through its wires on the first bump.
11. Connect the POSITIVE terminal first  
   *Tool:* Crescent wrench  
   *Order: free; must come after:* 10  
   **SAFETY step**  
   *After the step:* Assembly mirrors disassembly: positive first, negative last.
12. Connect the negative terminal  
   *Tool:* Crescent wrench  
   *Order: free; must come after:* 11
13. Flip the main circuit breaker lever down — battery power is back  
   *Tool:* Hands and eyes  
   *Order: free; must come after:* 12  
   *After the step:* The breaker button disconnects the batteries; the lever down reconnects them.
14. Close the battery compartment door  
   *Tool:* Hands and eyes  
   *Order: free; must come after:* 12
15. Refit the covers  
   *Tool:* Hands and eyes  
   *Order: free; must come after:* 14, 13  
   *After the step:* Without the covers, dirt gets into the compartment and fingers wander to the terminals.
16. Put the new pair on a full first charge  
   *Tool:* Charger  
   *Order: free; must come after:* 15  
   *After the step:* First charge: a full one, and only with the stock charger — it sets the pair's lifespan.

**Test:** The joystick wakes up, the charge gauge creeps up. Brenna checks the terminal torque. She nods!  
**What you learn:** Batteries are replaced only in pairs of the same type, capacity and age. Disassembly: negative off first. Assembly: positive on first. A new pair's first charge is a full one, with the stock charger.  
**Client says:** Brenna: “By the book, no fuss. You'll make a technician yet, zombie.”  

---

### G3. Toe: chair pulls sideways
- **Client:** Tavr the Centaur (courier)  
- **Wheelchair:** Invacare 9000 (standard folding)  
- **Symptom:** The centaur's courier chair: wheels intact, pressure seems fine, but it pulls sideways and “eats” the tires. A classic — the toe is out. Measure, don't guess.

**Repair steps**

1. Check both tires with the pressure gauge: the pressures must match  
   *Tool:* Pressure gauge  
   *Hint:* Barty: “See, I said pump it up! I'm right this time, aren't I?!”  
   *After the step:* Unequal pressure mimics bad toe alignment — rule it out first.
2. Measure the distance between the rims, front and back, with the tape measure  
   *Tool:* Tape measure  
   *Order: free; must come after:* 1  
   *After the step:* The difference between the front and back measurements is the toe.
3. Loosen the axle plate bolts  
   *Tool:* Hex key (Allen wrench)  
   *Order: free; must come after:* 2  
   *After the step:* The plate holds the axle: loosen it and you can move the wheel.
4. Set the wheels parallel (bring the measurement difference to zero)  
   *Tool:* Hands and eyes  
   *Order: free; must come after:* 3  
   *Mini-game:* gap
5. Tighten the plate bolts in a criss-cross pattern  
   *Tool:* Hex key (Allen wrench)  
   *Order: free; must come after:* 4  
   *After the step:* Criss-cross — so the plate doesn't skew while tightening.
6. Re-measure with the tape, front and back  
   *Tool:* Tape measure  
   *Order: free; must come after:* 5  
   *After the step:* Tightening may have shifted the geometry — always re-measure.

**Test:** You push the chair across the workshop — it rolls straight as an arrow. Tavr stamps a hoof with delight.  
**What you learn:** Chair pulls sideways with sound wheels? First equalize the tire pressure, then check the toe: the distance between the rims at the front and back should match (tolerance ~1 mm). Adjust at the axle plate, tighten criss-cross, then re-measure.  
**Client says:** Tavr: “It rolls straight! Four legs good, but true wheels — better.”  

---

### G4. VR2: 2 bars flash
- **Client:** Master Brenna  
- **Wheelchair:** Quickie Pulse 6 (mid-wheel drive, VR2 joystick)  
- **Symptom:** The Guild's exam wheelchair: on power-up the VR2 battery indicator flashes quickly with two bars, the wheelchair won't move. Find the cause by measuring, not guessing.

**Repair steps**

1. Decode the VR2 indicator flash using the code table  
   *Tool:* Hands and eyes  
   *Value from the manual:* 2 bars flash quickly. What is it? — ✅ Left motor disconnected (the controller can't see it); ❌ Battery voltage low; ❌ Brake fault (solenoid)  
   *After the step:* Fast flashing of the indicator bars is a fault code, not the charge level.
2. Check charge: multimeter on the joystick charging socket, contacts 1(+) and 2(−)  
   *Tool:* Multimeter  
   *Order: free; must come after:* 1  
   *Mini-game:* meter  
   *After the step:* The Code 2 flowchart starts with battery charge.
3. Turn off power on the VR2 joystick  
   *Tool:* Hands and eyes  
   **SAFETY step**  
   *Hint:* Brenna: “Turned it off? Now check that you turned it off.”  
   *After the step:* Connectors and brushes are only touched with the chair powered off.
4. Disconnect the left motor's 4-pin connector from the control module  
   *Tool:* Hands and eyes  
   *Order: free; must come after:* 3, 1  
   *After the step:* The connector is intact, no signs of overheating, it sat tight. So the problem is deeper.
5. Measure resistance between the two lower (thick) contacts of the motor connector  
   *Tool:* Multimeter  
   *Order: free; must come after:* 4, 2  
   *Mini-game:* meter  
   *After the step:* This is the “brushes + winding” circuit. Normal is about 0.5–0.9 Ω.
6. Unscrew the brush holder caps with a flat screwdriver  
   *Tool:* Screwdriver  
   *Order: free; must come after:* 5, 3  
   *Hint:* Barty: “Cap tight? Lean on it with all your weight!” — no, the cap's plastic breaks easily.  
   *After the step:* The cap is plastic — no excess force.
7. Take the brushes out one at a time and assess their wear  
   *Tool:* Hands and eyes  
   *Order: free; must come after:* 6  
   *Value from the manual:* The left motor's brush is 4 mm, the end is chipped. Decision? — ✅ Less than 1/4" (≈6 mm) — replace brushes in both motors; ❌ 4 mm will still work — put them back; ❌ Replace just this one brush  
   *After the step:* Remember how the brush sat: the new one goes in the same way round.
8. Insert the new brushes the same way round as the old ones — in both motors  
   *Tool:* Hands and eyes  
   *Order: free; must come after:* 7  
   *After the step:* A brush put in the other way round takes a long time to bed in against the commutator.
9. Screw the brush holder caps back on with the screwdriver, no force  
   *Tool:* Screwdriver  
   *Order: free; must come after:* 8  
   *After the step:* A plastic cap strips easily — snug it down and stop.
10. Reconnect the left motor's 4-pin connector to the control module  
   *Tool:* Hands and eyes  
   *Order: free; must come after:* 9, 3  
   *After the step:* Push the connector in until it clicks; don't pull on the wires.
11. Disengage both motors' gearboxes: freewheel levers  
   *Tool:* Hands and eyes  
   *Order: free; must come after:* 9  
   **SAFETY step**  
   *After the step:* The wheels are no longer connected to the motors: the run-in won't move the wheelchair.
12. Turn the power on for the break-in  
   *Tool:* Hands and eyes  
   *Order: free; must come after:* 10  
   *After the step:* No blinking — the motor is detected again.
13. Break in the brushes for 20–30 min: joystick alternately forward and reverse  
   *Tool:* Hands and eyes  
   *Order: free; must come after:* 12, 11  
   *After the step:* New brushes are broken in first: that beds them in, and a later resistance reading is accurate.
14. Turn the power off after the break-in  
   *Tool:* Hands and eyes  
   *Order: free; must come after:* 13  
   *After the step:* Per the manual, after the work: power off first, then the gears go back into engagement.
15. Re-engage the gearboxes: levers to drive mode  
   *Tool:* Hands and eyes  
   *Order: free; must come after:* 14  
   *After the step:* Check: power off, push from behind — the wheelchair doesn't roll. That means the gears are engaged.

**Test:** Power on: the indicator glows steady, no blinking. The wheelchair goes straight, both motors pull equally. Brenna checks that the gearboxes are engaged. She nods.  
**What you learn:** The VR2 joystick reports faults by fast blinking of the indicator bars: 2 bars — the left motor isn't detected. First check the charge and connector, then a multimeter on the thick contacts. 0–1.5 Ω — the motor is OK, the controller is at fault. Open circuit — brushes: shorter than 1/4" they're replaced in both motors and broken in for 20–30 minutes.  
**Client says:** Brenna: “You didn't replace the controller ‘just in case’ — you're a technician already. The rest is experience.”  

---

### G5. Q-Logic: #203 — brake disconnected
- **Client:** Master Brenna  
- **Wheelchair:** Quantum Q6 Edge (mid-wheel drive, Q-Logic joystick)  
- **Symptom:** The Guild's exam wheelchair: on power-up the Q-Logic display shows “#203”, the wheelchair won't move. Follow the manufacturer's flowchart from start to finish, no improvising.

**Repair steps**

1. Find the display code in the Q-Logic table  
   *Tool:* Hands and eyes  
   *Value from the manual:* Display: “#203”. What is it? — ✅ Brake 1 (left motor) isn't detected: connector, wiring, or the brake itself; ❌ Joystick out of range — calibrate; ❌ Battery empty — just charge it  
   *After the step:* Brake 1 is the brake of motor M1, the left one by default.
2. Check charge: multimeter on the joystick charging socket  
   *Tool:* Multimeter  
   *Order: free; must come after:* 1  
   *Mini-game:* meter  
   *After the step:* The flowchart assumes the batteries are charged. Check, don't take it on faith.
3. Put both freewheel levers into drive mode (up)  
   *Tool:* Hands and eyes  
   *Order: free; must come after:* 1, 2  
   **SAFETY step**  
   *Hint:* Barty: “Yank the levers with your foot, it's faster!” — no: the manual forbids it — you'll bend the lever and the brake.  
   *After the step:* Drive mode — the motor brakes are engaged: the chair won't roll away.
4. Power-cycle the joystick  
   *Tool:* Hands and eyes  
   *Order: free; must come after:* 3  
   *After the step:* The code remains — so it's not the levers. We go further along the chart.
5. Turn off the joystick power  
   *Tool:* Hands and eyes  
   *Order: free; must come after:* 4  
   **SAFETY step**  
   *After the step:* The power module and motor connectors are only disconnected with the power off.
6. Remove the rear shroud: wing knob and clips  
   *Tool:* Hands and eyes  
   *Order: free; must come after:* 3  
   *After the step:* The shroud is held by a knob and clips — no tools needed.
7. Unscrew the power module screws on the rear frame  
   *Tool:* Screwdriver  
   *Order: free; must come after:* 5, 6  
   *After the step:* Don't pull on the wires: the module just swings out to give access to the connectors.
8. Unplug the left motor harness connector from the power module  
   *Tool:* Hands and eyes  
   *Order: free; must come after:* 7, 5  
   *After the step:* Pull on the connector body, not the wires.
9. Measure the brake resistance: pins 3–4 of the left motor connector  
   *Tool:* Multimeter  
   *Order: free; must come after:* 8  
   *Mini-game:* meter  
   *After the step:* Pins 3–4 are the brake coil. Pins 1–2 are the motor winding.
10. Follow the flowchart: unbolt it with a socket wrench and replace the motor/brake assembly  
   *Tool:* Socket wrench  
   *Order: free; must come after:* 9  
   *Value from the manual:* Left brake — open circuit. What does the flowchart say? — ✅ Replace the left motor with its brake assembly and test the system; ❌ Replace the power module; ❌ Calibrate the joystick with the programmer  
   *After the step:* The motor and brake are one unit (motor/brake assembly): replaced as a whole.
11. Connect the new motor's connector to the power module  
   *Tool:* Hands and eyes  
   *Order: free; must come after:* 10  
   *After the step:* Don't pull on the wires: the connector should click in without strain on the harness.
12. Screw the power module back in place  
   *Tool:* Screwdriver  
   *Order: free; must come after:* 11  
   *After the step:* Screws all the way in, without stripping the threads.
13. Refit the rear shroud  
   *Tool:* Hands and eyes  
   *Order: free; must come after:* 12
14. Turn on the joystick power  
   *Tool:* Hands and eyes  
   *Order: free; must come after:* 13, 3  
   *After the step:* #203 is gone — the new brake is detected.
15. Brake test: level ground, low speed, joystick gently forward until the brake clicks, then back, left, right  
   *Tool:* Hands and eyes  
   *Order: free; must come after:* 14  
   *After the step:* In each direction the brake should click audibly after a couple of seconds.

**Test:** #203 is gone. The brake clicks in every direction; on a slope the wheelchair holds firm. Brenna marks it in the exam log.  
**What you learn:** Q-Logic displays the error number: #203/#204 — brake 1/2 not responding. Quantum flowchart: both freewheel levers to drive mode, disconnect the power module, pins 3–4 on the motor connector should read about 80 Ω. No 80 Ω — replace the motor with its brake assembly. The power module is replaced only if both brakes are fine.  
**Client says:** Brenna: “Didn't try to calibrate the joystick for a brake error — already smarter than half the fortune-tellers at the fair.”  

---

### G6. Replacing a battery pair: Q6 Edge 2.0
- **Client:** Master Brenna  
- **Wheelchair:** Quantum Q6 Edge 2.0 (NF-22 batteries, AGM or gel)  
- **Symptom:** The Guild's second exam chair: same job — a battery pair — but a different chair. Whoever works from memory of the Edge 4 fails. The Q6 Edge 2.0 manual is on the bench.

**Repair steps**

1. Turn off the power at the joystick  
   *Tool:* Hands and eyes  
   **SAFETY step**  
   *Hint:* Brenna: “Rule one is the same as on the Edge 4: kill the power. Rule two: check that you did.”  
   *After the step:* Work only on a powered-down wheelchair.
2. Check that both freewheel levers are up — drive mode  
   *Tool:* Hands and eyes  
   **SAFETY step**  
   *After the step:* Levers up means the motor brakes are engaged: the chair won't roll off while you're in the compartment.
3. Remove the shroud that covers the batteries  
   *Tool:* Hands and eyes  
   *Order: free; must come after:* 1, 2  
   *Value from the manual:* Where are the batteries on the Q6 Edge 2.0? — ✅ Under the FRONT shroud: squeeze the release handles, lift up and away from the base; ❌ Under the rear shroud behind two yellow latches; ❌ Under the seat: take the seat off the base  
   *After the step:* No tools — release handles. But first find in the manual WHICH shroud.
4. Disconnect the quick-release battery harness connectors  
   *Tool:* Hands and eyes  
   *Order: free; must come after:* 1, 2, 3  
   **SAFETY step**  
   *After the step:* Connector apart — the batteries are isolated from the power module. Pull the connector body, not the wire.
5. Lift the old batteries out of the tray: the front one first, then the rear  
   *Tool:* Hands and eyes  
   *Order: free; must come after:* 4  
   *Hint:* Barty: “I'll hold it! ...No. Still no. Fine.”  
   *After the step:* The batteries weigh 17 kg each: lift from a squat and keep them upright.
6. Disconnect the NEGATIVE terminal — always first  
   *Tool:* Crescent wrench  
   *Order: free; must come after:* 4, 5  
   **SAFETY step**  
   *After the step:* Negative off. The wrench must never touch two terminals at once: that's a short circuit.
7. Disconnect the positive terminal  
   *Tool:* Crescent wrench  
   *Order: free; must come after:* 6
8. Pick the new pair from the Guild catalog  
   *Tool:* Hands and eyes  
   *Order: free; must come after:* 7  
   *Value from the manual:* Which pair goes into the Q6 Edge 2.0? — ✅ Two new 12 V deep-cycle NF-22 AGM batteries — same type, capacity and age; ❌ One NF-22 AGM and one Group 24 gel — more capacity, more range!; ❌ One new NF-22 and last year's identical one (savings!)
9. Connect the harness to the POSITIVE terminals first  
   *Tool:* Crescent wrench  
   *Order: free; must come after:* 8  
   **SAFETY step**  
   *After the step:* Red wire to the red (+) terminal. Reassembly mirrors removal: positive first, negative last.
10. Connect the harness to the negative terminals  
   *Tool:* Crescent wrench  
   *Order: free; must come after:* 9  
   *After the step:* Black wire to the black (−) terminal. Tighten the fasteners.
11. Set the batteries in the tray  
   *Tool:* Hands and eyes  
   *Order: free; must come after:* 10  
   *Value from the manual:* How do the batteries sit in the Q6 Edge 2.0 tray? — ✅ Level on the bottom of the tray, terminals facing REARWARD: a front one and a rear one; ❌ Level on the bottom of the tray, terminals facing forward — closer to the front shroud, handier; ❌ On their side, terminals up — shorter wires that way  
   *After the step:* Both batteries stand level on the bottom of the tray, terminals facing rearward.
12. Join the quick-release harness connectors until they click  
   *Tool:* Hands and eyes  
   *Order: free; must come after:* 11  
   *After the step:* Assembly mirrors disassembly: terminals per the diagram, then the harness connectors.
13. Check the main breaker on the rear frame: button pushed in, not tripped  
   *Tool:* Hands and eyes  
   *Order: free; must come after:* 12  
   *After the step:* On the Q6 Edge 2.0 the breaker is a button on the rear frame. Tripped — rest a minute, then push it in.
14. Refit the front shroud until the latches click  
   *Tool:* Hands and eyes  
   *Order: free; must come after:* 12, 13  
   *After the step:* Without the shroud, dirt gets into the tray and hands reach for the terminals.
15. Put the new pair on a full first charge  
   *Tool:* Charger  
   *Order: free; must come after:* 14  
   *After the step:* First charge: a full one, and only with the stock charger — it sets the pair's lifespan.

**Test:** The joystick comes alive, the battery gauge is full. The harness connectors hold — Brenna checked them before the shroud went on. A nod.  
**What you learn:** Different chair, different access: on the Q6 Edge 2.0 the batteries sit under the FRONT shroud on latches, the harness unplugs with quick-release connectors, the breaker is a button on the rear frame. The batteries stand level in the tray with terminals rearward. The procedure is the same: a pair of one type and age, negative off first, positive on first, a full first charge.  
**Client says:** Brenna: “Not from memory — from the manual. That is what a technician is.”  

---
