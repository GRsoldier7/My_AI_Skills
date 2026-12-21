---
name: home-photo-nameplate-reader
description: Reads a homeowner's photo or typed label (nameplate, panel door, serial number, crack, stain, wiring, fixture) and turns it into dated facts, what cannot be told, and the one next photo. Use when a home question comes with a picture, a model number or a serial number, or asks how old or how big a unit is.
example-prompt: The label on my outdoor unit says Model 24ACC636A003, Serial 2214E12345. How old is it and how big is it?
metadata:
  author: aaron-deyoung
  version: "1.0"
  domain-category: home
  adjacent-skills: home-product-recall-lookup, home-fault-finder
  last-reviewed: "2026-12-21"
---

# Home photo and nameplate reader

Outcome: facts the owner can act on, each marked as read, decoded or guessed, and no invented detail.

## 1. Danger look first
Before reading anything, scan the photo for: open live panel, scorching or melted plastic, water on electrical parts, a bulging or leaking gas or refrigerant line, a disconnected or crushed flue, bulging wall or cracked framing, frayed garage spring. If one shows, say it in the first line with the safe action, then stop or go on.

## 2. Three lists, never mixed
- **Read**: text that is legible, copied character by character. Write `?` for an unclear character. Look-alikes: 0/O, 1/I/L, 5/S, 8/B, 2/Z.
- **Decoded**: worked out from the read text with a named source.
- **Cannot tell**: size, brand, rating or cause that the photo does not settle. A photo rarely proves depth, voltage, whether something is energised, or what is behind a wall.

## 3. Plate fields that change advice

| Item | Take from the plate |
|---|---|
| Outdoor AC or heat pump | model, serial, refrigerant type, minimum circuit ampacity (MCA), maximum fuse or breaker (MOP) |
| Furnace | model, serial, fuel, input BTU/h, temperature rise range |
| Water heater | model, serial, fuel, gallons, input, install date sticker |
| Electrical panel | maker, main breaker amps, panel rating, allowed breaker types, spaces free |
| Appliance | model and serial from the door edge or back, not the front badge |
| Motor or pump | volts, full-load amps, horsepower, speed, frame |
| Smoke or CO alarm | model, **manufacture date** on the back |

## 4. Decode with care
- **Age.** Serial codes differ by maker and by year. Open the maker's page first. If the maker publishes none, use a serial-code library such as building-center.org and say it is a third-party decode. Give week or month and year when the code gives it.
- The plate gives the **manufacture** date. Warranty often runs from the **installation** date, so ask for the paperwork.
- **Size.** Many cooling model numbers carry thousands of BTU/h (018, 024, 030, 036, 042, 048, 060). Divide by 12 for tons: 036 is 3 tons. Confirm on the maker's data sheet for that model. The size installed is not proof of the size needed.
- **Conflict.** If the plate disagrees with a note or an earlier answer, the plate wins. Say which older fact should be corrected, and why both can be true (a coil or furnace can be a different age from the outdoor unit).

## 5. Finish
- Offer the product recall lookup when the item can burn, shock, leak gas or fall.
- Ask for at most one more photo and say exactly how: what is in frame, how close, light from the side, cover on.
- Suggest the dated line for the private house record: `2026-05-04 | water heater | make, model, gallons, made 2015 week 22 | read from plate`.
- Never ask for a panel cover to be taken off for a photo. Tell the owner to keep the street address, faces, alarm codes and account numbers out of frame.

## Check
Every fact sits in one of the three lists. Every decode names its source. Nothing unreadable was filled in.
