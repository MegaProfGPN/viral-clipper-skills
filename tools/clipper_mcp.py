"""Local MCP for a reviewed clone. Start from the repo root. No arbitrary shell tool."""
import argparse
import asyncio
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.server.fastmcp import FastMCP

THIS = Path(__file__).resolve()
cli = argparse.ArgumentParser()
cli.add_argument("--repo", type=Path, default=Path.cwd())
cli.add_argument("--python", default=sys.executable, help="Python with Pillow and PyYAML")
cli.add_argument("--collect", action="store_true", help="Run the MCP client and print JSON")
args = cli.parse_args()
ROOT = args.repo.resolve()
TESTS = ROOT / "skills/viral-video-clipper-suite/tests/test_bundle_logic.py"
if not (ROOT / "tools/build_packs.py").is_file() or not TESTS.is_file():
    cli.error("Expected --repo to point to the bundle and the bundle regression suite to exist")
server = FastMCP("clipper-checks")
ENV = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONIOENCODING": "utf-8"}


def find_powershell() -> str:
    exe = shutil.which("pwsh") or shutil.which("powershell.exe") or shutil.which("powershell")
    if not exe:
        raise FileNotFoundError("Neither pwsh nor powershell.exe was found on PATH")
    return exe


def run(*command, cwd=ROOT):
    return subprocess.run(command, cwd=cwd, env=ENV, capture_output=True, timeout=240,
                          stdin=subprocess.DEVNULL,
                          creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                          encoding="utf-8", errors="replace")


@server.tool()
def revision() -> dict:
    """Identify the local commit and whether the tracked code or working tree changed."""
    head = run("git", "rev-parse", "HEAD")
    status = run("git", "status", "--porcelain")
    return {"head": head.stdout.strip() if head.returncode == 0 else None,
            "clean": status.returncode == 0 and not status.stdout,
            "python": run(args.python, "--version").stdout.strip()}


@server.tool()
def regression() -> dict:
    """Run the selected checkout’s bundle regression suite and capture the log."""
    result = run(args.python, "-B", str(TESTS))
    log = (result.stdout + result.stderr).replace(str(ROOT), "<repo>")
    log = log.replace(str(THIS.parent), "<audit>")
    log = log.replace(str(Path.home()), "<home>")
    return {"exit": result.returncode, "log": log.strip()}


@server.tool()
def chat_spikes() -> dict:
    """Check H6 and H7 using deletion-only, batched, and separate messages."""
    tool = ROOT / "skills/chat-spike-finder/scripts/find_chat_spikes.py"
    renderer = {"message": {"runs": [{"text": "wow"}]}}
    msg = {"addChatItemAction": {"item": {"liveChatTextMessageRenderer": renderer}}}
    removed = {"markChatItemAsDeletedAction": {"targetItemId": "demo"}}
    cases = {"deletions": [[removed]] * 6, "batched": [[msg] * 6], "separate": [[msg]] * 6}
    answers = {}
    with tempfile.TemporaryDirectory() as tmp:
        for name, groups in cases.items():
            source, out = Path(tmp) / "test.jsonl", Path(tmp) / (name + ".json")
            events = [{"replayChatItemAction": {"videoOffsetTimeMsec": "300000", "actions": group}}
                      for group in groups]
            source.write_text("\n".join(map(json.dumps, events)), encoding="utf-8")
            result = run(args.python, "-B", str(tool), str(source), "--out", str(out))
            if result.returncode or not out.exists():
                answers[name] = {"error": result.stderr[-250:], "exit": result.returncode}
                continue
            data = json.loads(out.read_text(encoding="utf-8"))
            answers[name] = {"exit": result.returncode, "messages": data["total_messages"],
                             "spikes": len(data["spikes"]), "first": data["spikes"][:1]}
    return answers


@server.tool()
def caption_dependency() -> dict:
    """Run the installed caption help for four targeted packs and a core control in temporary workspaces."""
    ps = find_powershell()
    results = {}
    for pack in ("gaming", "core", "podcast", "reaction", "growth-youtube"):
        with tempfile.TemporaryDirectory() as tmp:
            installer = ROOT / "skills/clipper/scripts/install.ps1"
            ps_args = [ps, "-NoProfile"]
            if Path(ps).name.lower().startswith("powershell"):
                ps_args.extend(["-ExecutionPolicy", "Bypass"])
            ps_args.extend(["-File", str(installer), "-SourceSkills", str(ROOT / "skills"), "-Workspace", tmp, "-Pack", pack])
            setup = run(*ps_args)
            skills = Path(tmp) / ".agents/skills"
            script = skills / "video-add-captions/scripts/build_caption_review.py"
            if setup.returncode or not script.is_file():
                results[pack] = {"install": setup.returncode, "cli_file": script.is_file(),
                                 "error": setup.stderr[-300:]}
                continue
            smoke = run(args.python, "-B", str(script), "--help", cwd=tmp)
            results[pack] = {"install": setup.returncode, "sync": "SYNC CHECK OK" in setup.stdout,
                             "count": len(list(skills.glob("*/SKILL.md"))), "cli": smoke.returncode,
                             "projectlib": (skills / "video-understand/scripts/projectlib.py").is_file(),
                             "last_error": smoke.stderr.splitlines()[-1:] }
    return results


async def collect():
    params = StdioServerParameters(command=sys.executable, args=[
        "-B", str(THIS), "--repo", str(ROOT), "--python", args.python],
        env={k: v for k, v in ENV.items() if k in {
            "PATH", "Path", "SYSTEMROOT", "SystemRoot", "USERPROFILE", "TEMP", "TMP",
            "LOCALAPPDATA", "APPDATA", "COMSPEC", "PATHEXT", "PROGRAMFILES",
            "SYSTEMDRIVE", "HOMEDRIVE", "HOMEPATH", "PROGRAMDATA", "PROGRAMFILES(X86)",
            "PYTHONDONTWRITEBYTECODE", "PYTHONIOENCODING", "HOME", "WINDIR", "windir"}})
    async with stdio_client(params) as pipes, ClientSession(*pipes) as session:
        info = await session.initialize()
        tools = (await session.list_tools()).tools
        data = {"protocol": info.protocolVersion, "server": info.serverInfo.name,
                "tools": [t.name for t in tools]}
        for name in ("revision", "regression", "chat_spikes", "caption_dependency", "revision"):
            result = await session.call_tool(name, {})
            if result.isError:
                raise RuntimeError(result.content[0].text)
            key = "after" if name == "revision" and name in data else name
            data[key] = result.structuredContent or json.loads(result.content[0].text)
            print(f"completed {key}", file=sys.stderr, flush=True)
        print(json.dumps(data, indent=2))


if __name__ == "__main__":
    if args.collect:
        asyncio.run(collect())
    else:
        server.run(transport="stdio")
