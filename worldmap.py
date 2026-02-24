"""
worldmap.py
===========
Module for reading, editing, and saving NSMBW world map data.
Integrates with Reggie-Next's existing archive.U8 class.

World map data lives in:
    <game root>/Object/RouteInfo.arc

Inside that archive, each world has:
    W{n}/pointW{n}.csv   — level nodes
    W{n}/routeW{n}.csv   — paths between nodes
    (multi-segment worlds use pointW{n}a.csv, pointW{n}b.csv, etc.)

pointW{n}.csv column layout (NO header row, positional):
    Col 0: row index (integer)
    Col 1: node ID string  e.g. "W101", "W1C0", "Fb00"
    Col 2: demo/event flags  e.g. "" or "kuribo2,stop"
    Col 3: open-path destinations  e.g. "W105,W106,W1K3"  (comma-sep node IDs)
    Col 4: route object IDs  e.g. "RW104Fb00,kuribo"
    Col 5: unknown (usually empty)
    Col 6: secret-exit destinations  e.g. "RW103W1W0"
    Col 7: unknown (usually empty)
    Col 8: unknown (usually empty)

Usage (standalone test):
    python worldmap.py path/to/RouteInfo.arc

Usage (from Reggie):
    from worldmap import WorldMapManager
    mgr = WorldMapManager()
    mgr.load(arc_bytes)
    w1 = mgr.get_world(1)
    node = w1.add_level(node_id="W108", open_paths=["W107"])
    new_arc_bytes = mgr.save()
"""

import csv
import io
import os
import sys

# ---------------------------------------------------------------------------
# Column indices for pointW*.csv  (no header row)
# ---------------------------------------------------------------------------
COL_INDEX      = 0   # Integer row index
COL_NODE_ID    = 1   # String node identifier  e.g. "W101"
COL_FLAGS      = 2   # Demo/event flags  e.g. "kuribo2,stop"
COL_OPEN_PATHS = 3   # Comma-sep node IDs reachable via normal exit
COL_ROUTE_IDS  = 4   # Route object IDs
COL_UNK5       = 5   # Unknown
COL_SECRET     = 6   # Secret-exit destinations
COL_UNK7       = 7   # Unknown
COL_UNK8       = 8   # Unknown
POINT_NUM_COLS = 9   # Total columns to preserve


# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------

class LevelNode:
    """
    One row in pointW{n}.csv.

    Stores the raw positional columns so round-trip saves are lossless.
    Use the named properties for readable access.
    """

    def __init__(self, cols: list):
        """
        Args:
            cols: List of strings, one per CSV column.
                  Will be padded to POINT_NUM_COLS if shorter.
        """
        self._cols = list(cols)
        while len(self._cols) < POINT_NUM_COLS:
            self._cols.append("")

    @property
    def row_index(self) -> int:
        try:
            return int(self._cols[COL_INDEX])
        except (ValueError, IndexError):
            return -1

    @property
    def node_id(self) -> str:
        """String identifier e.g. 'W101', 'W1C0', 'Fb00'."""
        return self._cols[COL_NODE_ID] if len(self._cols) > COL_NODE_ID else ""

    @property
    def flags(self) -> str:
        return self._cols[COL_FLAGS] if len(self._cols) > COL_FLAGS else ""

    @property
    def open_paths(self) -> list:
        raw = self._cols[COL_OPEN_PATHS] if len(self._cols) > COL_OPEN_PATHS else ""
        return [x.strip() for x in raw.split(",") if x.strip()] if raw.strip() else []

    @property
    def route_ids(self) -> list:
        raw = self._cols[COL_ROUTE_IDS] if len(self._cols) > COL_ROUTE_IDS else ""
        return [x.strip() for x in raw.split(",") if x.strip()] if raw.strip() else []

    @property
    def secret_paths(self) -> list:
        raw = self._cols[COL_SECRET] if len(self._cols) > COL_SECRET else ""
        return [x.strip() for x in raw.split(",") if x.strip()] if raw.strip() else []

    def is_level_node(self) -> bool:
        """True if this node represents an actual level (not a route point or enemy)."""
        nid = self.node_id
        return bool(nid) and not nid.startswith("Fb")

    def to_row(self) -> list:
        return list(self._cols)

    def __repr__(self):
        return (
            f"<LevelNode [{self.row_index}] id={self.node_id!r} "
            f"open={self.open_paths} secret={self.secret_paths}>"
        )


class RouteEntry:
    """One row in routeW{n}.csv. Stored as raw columns for lossless round-trip."""

    def __init__(self, cols: list):
        self._cols = list(cols)

    def to_row(self) -> list:
        return list(self._cols)

    @property
    def route_id(self) -> str:
        return self._cols[0] if self._cols else ""

    def __repr__(self):
        return f"<RouteEntry {self._cols}>"


# ---------------------------------------------------------------------------
# WorldMap
# ---------------------------------------------------------------------------

class WorldMap:
    """
    All node and route data for one world (or world segment).
    """

    def __init__(self, world: int, segment: str = ""):
        self.world = world
        self.segment = segment
        self.nodes: list[LevelNode] = []
        self.routes: list[RouteEntry] = []
        self._folder = f"W{world}"

    @property
    def point_filename(self) -> str:
        return f"pointW{self.world}{self.segment}.csv"

    @property
    def route_filename(self) -> str:
        return f"routeW{self.world}{self.segment}.csv"

    @property
    def point_full_path(self) -> str:
        return f"{self._folder}/{self.point_filename}"

    @property
    def route_full_path(self) -> str:
        return f"{self._folder}/{self.route_filename}"

    # ------------------------------------------------------------------
    # Parsing  (no header row)
    # ------------------------------------------------------------------

    def load_points_csv(self, csv_text: str):
        self.nodes = []
        reader = csv.reader(io.StringIO(csv_text))
        for row in reader:
            if not any(cell.strip() for cell in row):
                continue
            self.nodes.append(LevelNode(row))

    def load_routes_csv(self, csv_text: str):
        self.routes = []
        reader = csv.reader(io.StringIO(csv_text))
        for row in reader:
            if not any(cell.strip() for cell in row):
                continue
            self.routes.append(RouteEntry(row))

    # ------------------------------------------------------------------
    # Serialization  (no header row)
    # ------------------------------------------------------------------

    def dump_points_csv(self) -> str:
        buf = io.StringIO()
        writer = csv.writer(buf, lineterminator="\n")
        for node in self.nodes:
            writer.writerow(node.to_row())
        return buf.getvalue()

    def dump_routes_csv(self) -> str:
        buf = io.StringIO()
        writer = csv.writer(buf, lineterminator="\n")
        for route in self.routes:
            writer.writerow(route.to_row())
        return buf.getvalue()

    # ------------------------------------------------------------------
    # Editing helpers
    # ------------------------------------------------------------------

    def get_node(self, node_id: str) -> LevelNode | None:
        for node in self.nodes:
            if node.node_id == node_id:
                return node
        return None

    def next_row_index(self) -> int:
        if not self.nodes:
            return 0
        return max(n.row_index for n in self.nodes) + 1

    def add_level(
        self,
        node_id: str,
        open_paths: list = None,
        secret_paths: list = None,
        flags: str = "",
        route_ids: list = None,
    ) -> LevelNode:
        """
        Add a new level node to this world map.

        Args:
            node_id      : String ID for the new node e.g. "W108"
                           Convention: W{world}{level_number} for normal levels
                           W{world}C0 = castle, W{world}T0 = tower, etc.
            open_paths   : Node IDs unlocked after completing this level normally
                           e.g. ["W107"] means beating W108 opens W107
            secret_paths : Node IDs unlocked via secret exit
            flags        : Demo/event flags (usually leave empty "")
            route_ids    : Route object IDs (game usually auto-generates these)

        Returns:
            The newly created LevelNode.

        Raises:
            ValueError if node_id already exists.
        """
        if self.get_node(node_id) is not None:
            raise ValueError(
                f"Node '{node_id}' already exists in World {self.world}{self.segment}."
            )

        cols = [""] * POINT_NUM_COLS
        cols[COL_INDEX]      = str(self.next_row_index())
        cols[COL_NODE_ID]    = node_id
        cols[COL_FLAGS]      = flags
        cols[COL_OPEN_PATHS] = ",".join(open_paths) if open_paths else ""
        cols[COL_ROUTE_IDS]  = ",".join(route_ids) if route_ids else ""
        cols[COL_UNK5]       = ""
        cols[COL_SECRET]     = ",".join(secret_paths) if secret_paths else ""
        cols[COL_UNK7]       = ""
        cols[COL_UNK8]       = ""

        node = LevelNode(cols)
        self.nodes.append(node)
        print(f"[worldmap] Added node {node_id!r} to World {self.world}{self.segment}")

        # Auto-add route entries for each open and secret path connection.
        # Route IDs follow the pattern R{from}{to}, e.g. RW108W1C0.
        # Route CSV rows are simply: route_id,,,, (all other columns empty).
        for dest in (open_paths or []):
            self.add_route(node_id, dest)
        for dest in (secret_paths or []):
            self.add_route(node_id, dest)

        return node

    def add_route(self, from_id: str, to_id: str) -> "RouteEntry":
        """
        Add a route entry connecting from_id to to_id.
        Route ID will be R{from_id}{to_id}.
        Does nothing if the route already exists.
        """
        route_id = f"R{from_id}{to_id}"
        for r in self.routes:
            if r.route_id == route_id:
                return r
        entry = RouteEntry([route_id, "", "", "", ""])
        self.routes.append(entry)
        print(f"[worldmap] Added route {route_id!r}")
        return entry

    def level_nodes(self) -> list:
        """Return only nodes that represent actual levels (excludes Fb## route points)."""
        return [n for n in self.nodes if n.is_level_node()]

    def __repr__(self):
        return (
            f"<WorldMap W{self.world}{self.segment} "
            f"nodes={len(self.nodes)} routes={len(self.routes)}>"
        )


# ---------------------------------------------------------------------------
# WorldMapManager
# ---------------------------------------------------------------------------

class WorldMapManager:
    """
    Loads and saves RouteInfo.arc, exposing WorldMap objects for each world.
    """

    def __init__(self):
        self.worlds: dict[tuple, WorldMap] = {}
        self._arc = None

    def load(self, arc_bytes: bytes):
        try:
            from archive import U8
        except ImportError:
            raise ImportError(
                "Could not import archive.U8 — make sure worldmap.py is in "
                "the same directory as Reggie-Next's archive.py."
            )

        self._arc = U8.load(arc_bytes)
        self.worlds.clear()

        file_dict = {}
        for name, content in self._arc.files:
            if content is not None:
                file_dict[name] = content

        print(
            f"[worldmap] Archive contains {len(file_dict)} file(s): "
            f"{list(file_dict.keys())}"
        )

        for full_path, content in file_dict.items():
            filename = full_path.split("/")[-1]
            folder   = full_path.rsplit("/", 1)[0] if "/" in full_path else ""

            if not filename.startswith("pointW") or not filename.endswith(".csv"):
                continue

            stem = filename[len("pointW"):-len(".csv")]
            num_part = ""
            seg_part = ""
            for ch in stem:
                if ch.isdigit():
                    num_part += ch
                else:
                    seg_part += ch

            if not num_part:
                continue

            world_num = int(num_part)
            key = (world_num, seg_part)

            wmap = WorldMap(world=world_num, segment=seg_part)
            wmap._folder = folder

            wmap.load_points_csv(content.decode("utf-8", errors="replace"))

            route_full_path = f"{folder}/routeW{stem}.csv" if folder else f"routeW{stem}.csv"
            if route_full_path in file_dict:
                wmap.load_routes_csv(
                    file_dict[route_full_path].decode("utf-8", errors="replace")
                )

            self.worlds[key] = wmap

        print(f"[worldmap] Loaded {len(self.worlds)} world map segment(s).")

    def save(self) -> bytes:
        if self._arc is None:
            raise RuntimeError("No archive loaded. Call load() first.")

        def _set_file(full_path: str, data: bytes):
            for i, (name, content) in enumerate(self._arc.files):
                if name == full_path:
                    self._arc.files[i] = (full_path, data)
                    return
            self._arc.files.append((full_path, data))

        for wmap in self.worlds.values():
            _set_file(wmap.point_full_path, wmap.dump_points_csv().encode("utf-8"))
            if wmap.routes:
                _set_file(wmap.route_full_path, wmap.dump_routes_csv().encode("utf-8"))

        return self._arc.dump()

    def get_world(self, world_num: int, segment: str = "") -> WorldMap:
        key = (world_num, segment)
        if key not in self.worlds:
            raise KeyError(
                f"World {world_num}{segment} not found. "
                f"Available: {list(self.worlds.keys())}"
            )
        return self.worlds[key]

    def create_world(self, world_num: int, segment: str = "") -> WorldMap:
        key = (world_num, segment)
        if key in self.worlds:
            raise ValueError(
                f"World {world_num}{segment} already exists. Use get_world() to edit it."
            )
        wmap = WorldMap(world=world_num, segment=segment)
        self.worlds[key] = wmap
        print(f"[worldmap] Created new WorldMap W{world_num}{segment}.")
        return wmap

    def list_worlds(self) -> list:
        return sorted(self.worlds.keys())

    def print_summary(self):
        print(f"\n{'='*50}")
        print(f"RouteInfo.arc — {len(self.worlds)} world(s) loaded")
        print(f"{'='*50}")
        for key in sorted(self.worlds.keys()):
            wmap = self.worlds[key]
            level_nodes = wmap.level_nodes()
            print(
                f"\n  W{wmap.world}{wmap.segment}  "
                f"({len(wmap.nodes)} total nodes, "
                f"{len(level_nodes)} level nodes, "
                f"{len(wmap.routes)} routes)"
            )
            for node in wmap.nodes:
                paths_str  = f"  → {node.open_paths}" if node.open_paths else ""
                secret_str = f"  [secret→ {node.secret_paths}]" if node.secret_paths else ""
                print(f"    [{node.row_index:2d}] {node.node_id:<12}{paths_str}{secret_str}")


# ---------------------------------------------------------------------------
# Standalone entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python worldmap.py path/to/RouteInfo.arc [--add-test-level]")
        sys.exit(1)

    arc_path = sys.argv[1]
    with open(arc_path, "rb") as f:
        data = f.read()

    mgr = WorldMapManager()
    mgr.load(data)
    mgr.print_summary()

    if "--add-test-level" in sys.argv:
        print("\n--- Running add_level() test on World 1 ---")
        w1 = mgr.get_world(1)
        new_node = w1.add_level(
            node_id="W108",
            open_paths=["W1C0"],
        )
        print(f"Added: {new_node}")
        out_path = arc_path + ".modified.arc"
        with open(out_path, "wb") as f:
            f.write(mgr.save())
        print(f"Saved modified archive to: {out_path}")
