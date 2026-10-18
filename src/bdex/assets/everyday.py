"""Everyday household / office objects as rigid compound boxes with real-world dimensions (benchmark v2).

Frame convention as in tools.py: x along the object's long axis from the part the robot holds toward the "business"
end, z up when the object rests on a table. Box 0 is the region the jaws hold (`handle_box`); `handle_half` is its
half length along x, used to place the three grasp offsets (rear / middle / front of the held region).
Dimensions are typical of common items; display names feed only the semantic baseline and reports.
"""

from __future__ import annotations

from bdex.assets.tools import Tool
from bdex.geometry import Box, Compound

COL = dict(steel=(0.72, 0.74, 0.78, 1), wood=(0.70, 0.52, 0.33, 1), plastic=(0.15, 0.15, 0.17, 1),
           card=(0.20, 0.45, 0.80, 1), brass=(0.80, 0.65, 0.25, 1), board=(0.78, 0.62, 0.42, 1))


def _t(tid, family, name, boxes, handle_half, density, room, mu=0.5, split="train", **params):
    p = dict(handle_box=0, handle_half=handle_half, room=room, **params)
    return Tool(tid, family, name, Compound(boxes), p, density=density, friction=mu, split=split)


def tablespoon():
    # 15 cm handle (1.2 cm x 3 mm), bowl 4.5 x 3.2 cm sunk 8 mm below the handle, with a 6 mm front rim (a scoop lip)
    h = 0.075
    return _t("tablespoon", "spoon", "tablespoon", [
        Box((h, 0.006, 0.0015), (0, 0, 0), role="handle"),
        Box((0.004, 0.006, 0.005), (h + 0.002, 0, -0.004), role="neck"),
        Box((0.0225, 0.016, 0.001), (h + 0.026, 0, -0.008), role="bowl"),
        Box((0.0012, 0.016, 0.003), (h + 0.048, 0, -0.0055), role="rim_front"),
    ], h, 7800, "kitchen")


def dinner_fork():
    h = 0.065
    b = [Box((h, 0.006, 0.0015), (0, 0, 0), role="handle"),
         Box((0.012, 0.011, 0.0012), (h + 0.012, 0, -0.002), role="neck")]
    for k, y in enumerate((-0.0075, -0.0025, 0.0025, 0.0075)):
        b.append(Box((0.016, 0.0009, 0.001), (h + 0.04, y, -0.003), role=f"tine{k}"))
    b.append(Box((0.001, 0.0095, 0.0025), (h + 0.055, 0, -0.0045), role="tine_tips"))   # tips bent down ~3 mm
    return _t("dinner_fork", "fork", "dinner fork", b, h, 7800, "kitchen")


def butter_knife():
    h = 0.05
    return _t("butter_knife", "knife", "butter knife", [
        Box((h, 0.008, 0.004), (0, 0, 0), role="handle"),
        Box((0.05, 0.009, 0.001), (h + 0.05, 0, -0.003), role="blade"),
    ], h, 7800, "kitchen")


def wooden_spoon():
    h = 0.06
    return _t("wooden_spoon", "spoon", "wooden spoon", [
        Box((h, 0.008, 0.004), (0, 0, 0), role="handle"),
        Box((0.07, 0.008, 0.004), (h + 0.07, 0, 0), role="shaft"),
        Box((0.03, 0.022, 0.004), (h + 0.17, 0, -0.002), role="bowl"),
    ], h, 650, "kitchen")


def chopstick():
    h = 0.05
    return _t("chopstick", "chopstick", "chopstick", [
        Box((h, 0.0035, 0.0035), (0, 0, 0), role="handle"),
        Box((0.09, 0.003, 0.003), (h + 0.09, 0, 0), role="shaft"),
    ], h, 650, "kitchen")


def cutting_board_small():
    # 25 x 15 x 1.5 cm board with a 6 x 3 cm handle tab
    return _t("cutting_board", "board", "cutting board", [
        Box((0.03, 0.015, 0.0075), (0, 0, 0), role="handle"),
        Box((0.125, 0.075, 0.0075), (0.03 + 0.125, 0, 0), role="board"),
    ], 0.03, 650, "kitchen")


def ruler():
    h = 0.04
    return _t("ruler", "ruler", "30 cm ruler", [
        Box((h, 0.015, 0.0015), (0, 0, 0), role="handle"),
        Box((0.11, 0.015, 0.0015), (h + 0.11, 0, 0), role="blade"),
    ], h, 1200, "office")


def credit_card():
    # 8.6 x 5.4 cm x 1 mm (modelled 1.2 mm for contact robustness); held by its rear third
    return _t("credit_card", "card", "credit card", [
        Box((0.015, 0.027, 0.0006), (0, 0, 0), role="handle"),
        Box((0.028, 0.027, 0.0006), (0.015 + 0.028, 0, 0), role="card"),
    ], 0.015, 1300, "office")


def coin():
    # 2 euro coin: 25.75 mm x 2.2 mm, modelled as a square section standing in the x-z plane (thickness along y so
    # the jaws clamp its faces); upper half held, lower half (+x) is the working edge
    return _t("coin", "coin", "2 euro coin", [
        Box((0.0065, 0.0011, 0.0125), (0, 0, 0), role="held_half"),
        Box((0.0065, 0.0011, 0.0125), (0.013, 0, 0), role="edge_half"),
    ], 0.0065, 8500, "office")


def house_key():
    return _t("house_key", "key", "house key", [
        Box((0.0125, 0.001, 0.0125), (0, 0, 0), role="bow"),
        Box((0.018, 0.001, 0.004), (0.0125 + 0.018, 0, 0), role="blade"),
    ], 0.0125, 8500, "living_room")


def paper_clip_hook():
    # a large paper clip unbent into a hook: 1 mm wire, 9 cm, last 7 mm bent down
    h = 0.02
    return _t("paper_clip", "clip", "bent paper clip", [
        Box((h, 0.004, 0.0008), (0, 0, 0), role="loop"),
        Box((0.035, 0.0006, 0.0006), (h + 0.035, 0, 0), role="wire"),
        Box((0.0006, 0.0006, 0.0035), (h + 0.07, 0, -0.0035), role="hook"),
    ], h, 7800, "office")


def pencil():
    h = 0.05
    return _t("pencil", "pencil", "pencil", [
        Box((h, 0.0035, 0.0035), (0, 0, 0), role="handle"),
        Box((0.04, 0.0035, 0.0035), (h + 0.04, 0, 0), role="tip_part"),
    ], h, 650, "office")


def coat_hanger():
    # wire hanger straightened into a reach tool: 3 mm wire, 32 cm, last 2.5 cm bent down into a hook
    h = 0.05
    return _t("coat_hanger", "hanger", "wire coat hanger", [
        Box((h, 0.006, 0.006), (0, 0, 0), role="held_bend"),
        Box((0.135, 0.0015, 0.0015), (h + 0.135, 0, 0), role="wire"),
        Box((0.0015, 0.0015, 0.0125), (h + 0.27, 0, -0.011), role="hook"),
    ], h, 7800, "living_room")


def tv_remote_tool():
    h = 0.04
    return _t("tv_remote", "remote", "TV remote", [
        Box((h, 0.0225, 0.01), (0, 0, 0), role="rear"),
        Box((0.045, 0.0225, 0.01), (h + 0.045, 0, 0), role="front"),
    ], h, 500, "living_room")


def kitchen_inventory():
    return [tablespoon(), dinner_fork(), butter_knife(), wooden_spoon(), chopstick(), cutting_board_small()]


def office_inventory():
    return [ruler(), credit_card(), coin(), paper_clip_hook(), pencil()]


def living_inventory():
    return [coat_hanger(), house_key(), tv_remote_tool()]


def all_everyday():
    return kitchen_inventory() + office_inventory() + living_inventory()


def silicone_spatula():
    # kitchen silicone spatula: grippy (mu ~1.1), blade 7 x 5 cm x 3 mm on a slightly cranked neck
    # offset turner: the blade sits 2.2 cm below the handle (a cranked neck), as on most kitchen turners
    h = 0.045
    return _t("silicone_spatula", "spatula", "silicone spatula", [
        Box((h, 0.006, 0.004), (0, 0, 0), role="handle"),
        Box((0.03, 0.005, 0.003), (h + 0.03, 0, 0), role="neck"),
        Box((0.003, 0.005, 0.012), (h + 0.06, 0, -0.011), role="crank"),
        Box((0.035, 0.025, 0.0015), (h + 0.063 + 0.035, 0, -0.022), role="blade"),
    ], h, 1200, "kitchen", mu=1.1)


def eraser():
    # office eraser (6 x 2.2 x 1.2 cm block of soft rubber, mu ~1.0): the near half is held, the far half presses
    h = 0.015
    return _t("eraser", "eraser", "rubber eraser", [
        Box((h, 0.011, 0.006), (0, 0, 0), role="handle"),
        Box((0.015, 0.011, 0.006), (h + 0.015, 0, 0), role="pad"),
    ], h, 1300, "office", mu=1.0)


def couch_inventory():
    """Everything a person might grab in a living room / kitchen / office to fish a phone from under a sofa."""
    return [coat_hanger(), ruler(), wooden_spoon(), silicone_spatula(), dinner_fork(), tablespoon(), chopstick(),
            butter_knife(), credit_card(), paper_clip_hook(), tv_remote_tool(), pencil()]
