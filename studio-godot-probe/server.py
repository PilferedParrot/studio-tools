"""Studio probe MCP over stdio, for a single trusted debug project."""
import os
from typing import Annotated, Any
from pydantic import Field
from pathlib import Path
from contextlib import asynccontextmanager
from mcp.server.fastmcp import FastMCP, Context
from bridge import Probe


@asynccontextmanager
async def session(_):
    project = os.getenv("PROBE_PROJECT", Path(__file__).parent / "fixture")
    with Probe(os.environ["GODOT_BIN"], project) as probe:
        yield probe


app = FastMCP("Studio Godot Probe", lifespan=session)


@app.tool()
def scene_tree(ctx: Context, path: str = "", shader: str = "",
               offset: Annotated[int, Field(strict=True, ge=0, lt=10000)] = 0) -> dict[str, Any]:
    """Current scene nodes. Optional path substring and exact active shader res:// path.
    Pass next_offset with the same filters until null. Each page reads the live scene.
    scan_limit_reached means the 10,000-node ceiling left part of the scene unread.
    """
    return ctx.request_context.lifespan_context.call("find", path=path, shader=shader, offset=offset)


@app.tool()
def inspect_node(ctx: Context, node_id: str) -> dict[str, Any]:
    """Read a current scene node by its decimal ID string, including effective materials."""
    return ctx.request_context.lifespan_context.call("inspect", id=node_id)


@app.tool()
def preview(ctx: Context, node_id: str, field: str, value: bool | float, ttl_ms: int = 15000) -> dict[str, Any]:
    """One temporary edit. Fields are visible, layers, or uniform:NAME for a float on a single surface."""
    return ctx.request_context.lifespan_context.call("preview", id=node_id, field=field,
                                                      value=value, ttl_ms=ttl_ms)


@app.tool()
def restore(ctx: Context) -> dict[str, Any]:
    """Undo preview, preserving replacement values assigned by the game."""
    return ctx.request_context.lifespan_context.call("restore")


@app.tool()
def diagnostics(ctx: Context) -> dict[str, Any]:
    """Display backend, node count, process time, recent console errors and preview state."""
    return ctx.request_context.lifespan_context.call("stats")


if __name__ == "__main__":
    app.run(transport="stdio")
