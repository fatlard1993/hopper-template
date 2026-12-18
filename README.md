# Hopper Template

<a href="https://fatlard1993.github.io/ender-index/mod/github/fatlard1993/hopper-template"><img src="https://fatlard1993.github.io/ender-index/badge.svg" alt="Get it on ender index"></a>

A hopper that keeps a sample in each slot and shuts the ones it is not using: a five-item filter made out of a hopper's own rules.

![A hopper made into a filter: iron, gold and redstone kept as samples, Keep on, and the two unused slots shut](screenshots/filter-screen.png)

## The two switches

Right-click a hopper: under each of its five slots is an **Off** switch, and one **Keep** switch, up by the title, for the whole hopper.

- **Keep**: no slot gives up its last item. Whatever is left there stays as a sample of what that slot is for.
- **Off**: that slot takes nothing and gives nothing, by hand or by hopper. It is shown locked, so you cannot put something into a slot that would never give it back.

## Why that makes a filter

A hopper takes an incoming item into a slot already holding that item, or into an empty one. So:

1. Put one of each item you want through, up to five.
2. Turn **Keep** on, so those samples never leave.
3. Switch **off** any slot you are not using.

There are now no empty slots to catch anything else, and every remaining slot already knows what it holds. Anything else offered to the hopper is refused. Nothing new is tracked and no new block is added: it is the hopper's own merge rule, with the two gaps closed.

## Good to know

- A hopper placed before this mod behaves exactly as it did. Nothing is written to a hopper nobody has touched, so a world where this was installed and not used carries no trace of it.
- The settings live on the hopper, so they save, load, and travel with it.
- Feed the filter with more than one of each item if you want it to pass items on. One of an item with **Keep** on is a sample and stays put; the second one through is the one that moves.

## For server owners

### Installing

Server-side, with [Fabric API](https://modrinth.com/mod/fabric-api), and [Pandorical](https://github.com/fatlard1993/pandorical) is required on the server. A player needs Pandorical on their client to change the switches; without it they get the vanilla hopper screen, and switches already set keep working.

### Development

Installing is in [DEVELOPMENT.md](DEVELOPMENT.md).

### License

MIT, see [LICENSE](LICENSE).
