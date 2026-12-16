# Design check for a home-lab service

One page per service. Facts checked against official Proxmox and Tailscale documentation on 2026-12-16.

## Where should it run?

| Choose | When | Watch out |
|---|---|---|
| LXC container, unprivileged | one Linux service, low overhead, needs a folder or GPU from the host | shares the host's kernel; a kernel fault or a frozen disk hits everybody |
| VM | Docker with many services, its own kernel or modules, strangers can reach it, live migration | memory is set aside; a little slower |
| Docker inside an LXC container | one small stack, owner accepts the extra care | needs `nesting` and `keyctl`; Proxmox itself points to a VM for container platforms |
| Proxmox's own "app container" from a Docker image | trying it out | a preview feature; not for data you need |
| On the Proxmox host | never for apps | an app fault becomes a fault of everything |

Default: one service, one unprivileged container. A group of Docker services: one VM.

## Questions

1. **Job.** What is it for, who misses it when it is down, and for how long is that fine?
2. **Data.** Where is the one true copy? How big, how fast does it grow? What can be made again and what cannot?
3. **Restore.** Which job backs it up, where to, and is that another machine? A folder from the host is in no container backup and blocks snapshots. When was a restore last tried?
4. **Reach.** Who needs it: this machine, the home network, the tailnet, the internet? Choose the smallest. Public access is its own decision with its own yes.
5. **Failure.** What does it need to start (DNS, storage, database, sign-in)? Does it sit on the thing it watches? A monitor on the host it monitors goes silent with it. Circles (DNS runs on a machine that needs DNS to start) are a stop.
6. **Room.** Measured peak of memory, processor and disk over days, not the maker's minimum. Does the host still hold everybody when all peak together?
7. **Upkeep.** How does it update, who notices a new version, how do you go back after a data change?
8. **Bots.** How does an agent look at it without full rights: a read-only token, a fixed-command SSH account, a metrics port? Decide it now; added later it tends to become "give it root".
9. **Exit.** How do you get the data out and remove it?

## Signs of a bad split

- Two services always get changed or restarted together: they are one service.
- One container has three unrelated jobs: one upgrade can break three things.
- Two services write to the same folder or database: one must own it.
- A secret has to be copied to a third place: the boundary is in the wrong spot.

## Output

```
Service: [name]   Runs in: [kind], because [one reason]
Data: [place, size, growth]   Restore: [job, target, last test]
Reach: [smallest circle]   Needs: [dependencies]
Room: [measured peak vs free]   Update and back: [how]
Bot access: [how]   Unknown: [list]
Recommend: [option]   Would change my mind: [fact]
```
