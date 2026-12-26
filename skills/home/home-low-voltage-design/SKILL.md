---
name: home-low-voltage-design
description: Designs home camera, network cabling, alarm, doorbell and smart-device installs, covering goals, placement, power budget, recording space, battery backup, cable runs, surge protection and what keeps working offline. Use when planning or checking security cameras, PoE switches, recorders, old alarm wiring, smart locks, sensors or structured cabling.
example-prompt: Six PoE cameras at 12 watts and 8 megabits per second, a switch with a 120 watt budget, 14 days of recording and 30 minutes on battery. Will it work?
metadata:
  author: aaron-deyoung
  version: "1.0"
  domain-category: home
  adjacent-skills: home-project-planner
  last-reviewed: "2026-12-21"
---

# Home low-voltage design

Outcome: a parts list that works on the worst night, not only at noon on the first day.

## 1. Goal before gear
For each camera or sensor write: the place, the question it must answer (is someone there, who is it, what plate), and the distance. Pixels per foot decide the lens. A wide camera that covers everything identifies no one. Pick the few places a person must pass.

## 2. Numbers, in this order
Use a calculator and show each line. Megabits are not megabytes: divide by 8.

1. **Power.** Add the maximum draw of every device from its data sheet, with infrared, heater and motors on. Compare it with the switch's total PoE budget **and** the per-port class. Aim at 80 percent of budget or less.
2. **Recording.** `GB = Mbps x 86,400 x days x cameras / 8,000`. That is the full-time figure. Then add room: formatted capacity is smaller than the label, and a full drive has no margin. Motion recording saves space by an amount no one can promise.
3. **Battery.** Add everything that must stay on: switch, cameras, recorder, router, modem or fibre box. `Wh = watts x hours`. Then allow for inverter loss and battery ageing, state both factors, and choose from the maker's **runtime chart at that load**. VA is not run time.
4. **Uplink.** Remote viewing uses upload speed.
5. **Cable.** 100 m is the limit for a copper Ethernet channel, patch cords included. Solid copper, never copper-clad aluminium, for PoE. The jacket must suit the place: riser, plenum, outdoor or direct burial.

State what was assumed. Name the one device whose data sheet could change the answer.

## 3. Build rules
- One home run per device, labelled at both ends, a service loop, and a spare cable to hard places.
- Keep away from mains wiring; cross at right angles. Never share a box or conduit with it.
- Outdoor runs and detached buildings: surge protection and bonding by the maker's guide and local electrical code; fibre between buildings avoids the ground problem.
- Drill down and seal. Make a drip loop. Put connections in a rated box.
- Cameras and smart devices go on their own network with no reach into computers. Change default passwords, turn on updates, prefer devices that work without the maker's cloud.

## 4. Old alarm wiring
Reuse the door and window contacts and good wire. Before anything is disconnected: photo of the panel board, zone list, and who monitors it. Smoke, heat and CO devices are life safety: they are never dropped, silenced or moved to an app-only system without listed alarms already in place. Keep the old panel armed until the new one is proven.

## 5. Failure table
Fill one line each: internet down, power out, router dead, recorder stolen, battery flat, phone lost, maker closes its cloud. Say what still records, still locks, still sounds.

## 6. Prove it
Night test with infrared on and a watt meter on the rack. Walk test at each camera, then read a face or plate from the recording, not the live view. Pull the plug and time the battery. Trip each sensor. Restore one clip from the last day of the retention period.

## 7. Law
Audio recording and pointing a camera at a neighbour's private space have state rules. Alarm contracting for others needs a license in many states. Some cities want an alarm registration. Look it up; give no legal view.

## Check
Power, storage and battery each show a sum, a margin and an assumption. Every life-safety device still sounds with the internet and power off.
