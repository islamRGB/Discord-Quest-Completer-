import os
import sys
import time
import json
import subprocess
import urllib.request
import threading

the_big_banner = r"""
  ██████╗ ██╗   ██╗███████╗███████╗████████╗
 ██╔═══██╗██║   ██║██╔════╝██╔════╝╚══██╔══╝
 ██║   ██║██║   ██║█████╗  ███████╗   ██║   
 ██║▄▄ ██║██║   ██║██╔══╝  ╚════██║   ██║   
 ╚██████╔╝╚██████╔╝███████╗███████║   ██║   
  ╚══▀▀═╝  ╚═════╝ ╚══════╝╚══════╝   ╚═╝   
 ██████╗ ██████╗ ███╗   ███╗██████╗ ██╗     ███████╗████████╗███████╗██████╗ 
██╔════╝██╔═══██╗████╗ ████║██╔══██╗██║     ██╔════╝╚══██╔══╝██╔════╝██╔══██╗
██║     ██║   ██║██╔████╔██║██████╔╝██║     █████╗     ██║   █████╗  ██████╔╝
██║     ██║   ██║██║╚██╔╝██║██╔═══╝ ██║     ██╔══╝     ██║   ██╔══╝  ██╔══██╗
╚██████╗╚██████╔╝██║ ╚═╝ ██║██║     ███████╗███████╗   ██║   ███████╗██║  ██║
 ╚═════╝ ╚═════╝ ╚═╝     ╚═╝╚═╝     ╚══════╝╚══════╝   ╚═╝   ╚══════╝╚═╝  ╚═╝
"""

shit_colors = {
    "reset":   "\033[0m",
    "cyan":    "\033[96m",
    "green":   "\033[92m",
    "yellow":  "\033[93m",
    "red":     "\033[91m",
    "dim":     "\033[2m",
    "bold":    "\033[1m",
}

def paint(color, text):
    return f"{shit_colors.get(color, '')}{text}{shit_colors['reset']}"

def show_the_banner():
    os.system("cls" if os.name == "nt" else "clear")
    print(paint("cyan", the_big_banner))
    print(paint("dim", "                         made by emodi"))
    print()

def is_discord_even_open():
    if sys.platform == "win32":
        running_stuff = subprocess.run(["tasklist"], capture_output=True, text=True)
        return (
            "Discord.exe" in running_stuff.stdout or
            "DiscordCanary.exe" in running_stuff.stdout or
            "DiscordPTB.exe" in running_stuff.stdout
        )
    else:
        found_it = subprocess.run(["pgrep", "-i", "discord"], capture_output=True, text=True)
        return found_it.returncode == 0

def find_discord_exe():
    local_crap = os.getenv("LOCALAPPDATA", "")
    roaming_crap = os.getenv("APPDATA", "")
    folders_to_check = [
        os.path.join(local_crap, "Discord"),
        os.path.join(local_crap, "DiscordCanary"),
        os.path.join(local_crap, "DiscordPTB"),
        os.path.join(roaming_crap, "Discord"),
    ]
    for some_folder in folders_to_check:
        if not os.path.exists(some_folder):
            continue
        for root_dir, sub_dirs, files_in_here in os.walk(some_folder):
            for one_file in files_in_here:
                if one_file.lower() == "discord.exe" and "app-" in root_dir:
                    return os.path.join(root_dir, one_file)
    return None

def nuke_discord_and_relaunch():
    print(paint("yellow", "  restarting discord with debug mode..."))
    subprocess.run(["taskkill", "/F", "/IM", "Discord.exe"], capture_output=True)
    subprocess.run(["taskkill", "/F", "/IM", "DiscordCanary.exe"], capture_output=True)
    subprocess.run(["taskkill", "/F", "/IM", "DiscordPTB.exe"], capture_output=True)
    time.sleep(2)
    the_exe = find_discord_exe()
    if not the_exe:
        return False
    subprocess.Popen([the_exe, "--remote-debugging-port=9222"])
    time.sleep(6)
    return True

def is_debug_port_open():
    try:
        with urllib.request.urlopen("http://localhost:9222/json", timeout=3) as r:
            tabs = json.loads(r.read().decode())
            return len(tabs) > 0
    except Exception:
        return False

def get_discord_debug_tab():
    try:
        with urllib.request.urlopen("http://localhost:9222/json", timeout=5) as r:
            all_tabs = json.loads(r.read().decode())
            for one_tab in all_tabs:
                if one_tab.get("type") == "page":
                    return one_tab
            if all_tabs:
                return all_tabs[0]
    except Exception:
        return None
    return None

def run_js_in_discord(the_js_code):
    try:
        import websocket
    except ImportError:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "websocket-client", "-q"])
        import websocket

    the_tab = get_discord_debug_tab()
    if not the_tab:
        return None, "no discord tab found"

    ws_url = the_tab.get("webSocketDebuggerUrl")
    if not ws_url:
        return None, "no websocket url"

    result_bucket = {"done": False, "value": None, "error": None}
    connected_event = threading.Event()

    def on_open(ws):
        connected_event.set()
        ws.send(json.dumps({
            "id": 1,
            "method": "Runtime.evaluate",
            "params": {
                "expression": the_js_code,
                "awaitPromise": True,
                "returnByValue": True,
                "timeout": 300000,
            }
        }))

    def on_message(ws, raw):
        try:
            parsed = json.loads(raw)
            if parsed.get("id") == 1:
                if "result" in parsed:
                    result_bucket["value"] = parsed["result"]
                elif "error" in parsed:
                    result_bucket["error"] = parsed["error"]
                result_bucket["done"] = True
        except Exception:
            pass

    def on_error(ws, err):
        result_bucket["error"] = str(err)
        result_bucket["done"] = True

    ws_conn = websocket.WebSocketApp(ws_url, on_open=on_open, on_message=on_message, on_error=on_error)
    t = threading.Thread(target=ws_conn.run_forever)
    t.daemon = True
    t.start()

    connected_event.wait(timeout=10)

    waited = 0
    while not result_bucket["done"] and waited < 310:
        time.sleep(1)
        waited += 1

    ws_conn.close()

    if result_bucket["error"]:
        return None, result_bucket["error"]
    return result_bucket["value"], None


the_quest_js_to_inject = r"""
(async () => {
    delete window.$;
    let wpRequire = webpackChunkdiscord_app.push([[Symbol()], {}, r => r]);
    webpackChunkdiscord_app.pop();

    let ApplicationStreamingStore = Object.values(wpRequire.c).find(x => x?.exports?.Z?.__proto__?.getStreamerActiveStreamMetadata)?.exports?.Z;
    let RunningGameStore, QuestsStore, ChannelStore, GuildChannelStore, FluxDispatcher, api;

    if (!ApplicationStreamingStore) {
        ApplicationStreamingStore = Object.values(wpRequire.c).find(x => x?.exports?.A?.__proto__?.getStreamerActiveStreamMetadata).exports.A;
        RunningGameStore = Object.values(wpRequire.c).find(x => x?.exports?.Ay?.getRunningGames).exports.Ay;
        QuestsStore = Object.values(wpRequire.c).find(x => x?.exports?.A?.__proto__?.getQuest).exports.A;
        ChannelStore = Object.values(wpRequire.c).find(x => x?.exports?.A?.__proto__?.getAllThreadsForParent).exports.A;
        GuildChannelStore = Object.values(wpRequire.c).find(x => x?.exports?.Ay?.getSFWDefaultChannel).exports.Ay;
        FluxDispatcher = Object.values(wpRequire.c).find(x => x?.exports?.h?.__proto__?.flushWaitQueue).exports.h;
        api = Object.values(wpRequire.c).find(x => x?.exports?.Bo?.get).exports.Bo;
    } else {
        RunningGameStore = Object.values(wpRequire.c).find(x => x?.exports?.ZP?.getRunningGames).exports.ZP;
        QuestsStore = Object.values(wpRequire.c).find(x => x?.exports?.Z?.__proto__?.getQuest).exports.Z;
        ChannelStore = Object.values(wpRequire.c).find(x => x?.exports?.Z?.__proto__?.getAllThreadsForParent).exports.Z;
        GuildChannelStore = Object.values(wpRequire.c).find(x => x?.exports?.ZP?.getSFWDefaultChannel).exports.ZP;
        FluxDispatcher = Object.values(wpRequire.c).find(x => x?.exports?.Z?.__proto__?.flushWaitQueue).exports.Z;
        api = Object.values(wpRequire.c).find(x => x?.exports?.tn?.get).exports.tn;
    }

    const supportedTasks = ["WATCH_VIDEO", "PLAY_ON_DESKTOP", "STREAM_ON_DESKTOP", "PLAY_ACTIVITY", "WATCH_VIDEO_ON_MOBILE"];

    let quests = [...QuestsStore.quests.values()].filter(x =>
        x.userStatus?.enrolledAt &&
        !x.userStatus?.completedAt &&
        new Date(x.config.expiresAt).getTime() > Date.now() &&
        supportedTasks.find(y => Object.keys((x.config.taskConfig ?? x.config.taskConfigV2).tasks).includes(y))
    );

    if (quests.length === 0) return "NO_QUESTS";

    let results = [];

    let doJob = async function () {
        const quest = quests.pop();
        if (!quest) return;

        const pid = Math.floor(Math.random() * 30000) + 1000;
        const applicationId = quest.config.application.id;
        const applicationName = quest.config.application.name;
        const questName = quest.config.messages.questName;
        const taskConfig = quest.config.taskConfig ?? quest.config.taskConfigV2;
        const taskName = supportedTasks.find(x => taskConfig.tasks[x] != null);
        const secondsNeeded = taskConfig.tasks[taskName].target;
        let secondsDone = quest.userStatus?.progress?.[taskName]?.value ?? 0;

        if (taskName === "WATCH_VIDEO" || taskName === "WATCH_VIDEO_ON_MOBILE") {
            const maxFuture = 10, speed = 7, interval = 1;
            const enrolledAt = new Date(quest.userStatus.enrolledAt).getTime();
            let completed = false;
            while (true) {
                const maxAllowed = Math.floor((Date.now() - enrolledAt) / 1000) + maxFuture;
                const diff = maxAllowed - secondsDone;
                const timestamp = secondsDone + speed;
                if (diff >= speed) {
                    const res = await api.post({ url: `/quests/${quest.id}/video-progress`, body: { timestamp: Math.min(secondsNeeded, timestamp + Math.random()) } });
                    completed = res.body.completed_at != null;
                    secondsDone = Math.min(secondsNeeded, timestamp);
                }
                if (timestamp >= secondsNeeded) break;
                await new Promise(resolve => setTimeout(resolve, interval * 1000));
            }
            if (!completed) {
                await api.post({ url: `/quests/${quest.id}/video-progress`, body: { timestamp: secondsNeeded } });
            }
            results.push("DONE:" + questName);

        } else if (taskName === "PLAY_ON_DESKTOP") {
            const res = await api.get({ url: `/applications/public?application_ids=${applicationId}` });
            const appData = res.body[0];
            const exeName = appData.executables.find(x => x.os === "win32").name.replace(">", "");
            const fakeGame = {
                cmdLine: `C:\\Program Files\\${appData.name}\\${exeName}`,
                exeName,
                exePath: `c:/program files/${appData.name.toLowerCase()}/${exeName}`,
                hidden: false, isLauncher: false,
                id: applicationId, name: appData.name,
                pid, pidPath: [pid],
                processName: appData.name, start: Date.now(),
            };
            const realGames = RunningGameStore.getRunningGames();
            const fakeGames = [fakeGame];
            const realGetRunningGames = RunningGameStore.getRunningGames;
            const realGetGameForPID = RunningGameStore.getGameForPID;
            RunningGameStore.getRunningGames = () => fakeGames;
            RunningGameStore.getGameForPID = (pid) => fakeGames.find(x => x.pid === pid);
            FluxDispatcher.dispatch({ type: "RUNNING_GAMES_CHANGE", removed: realGames, added: [fakeGame], games: fakeGames });
            await new Promise(resolve => {
                let fn = data => {
                    let progress = quest.config.configVersion === 1 ? data.userStatus.streamProgressSeconds : Math.floor(data.userStatus.progress.PLAY_ON_DESKTOP.value);
                    if (progress >= secondsNeeded) {
                        RunningGameStore.getRunningGames = realGetRunningGames;
                        RunningGameStore.getGameForPID = realGetGameForPID;
                        FluxDispatcher.dispatch({ type: "RUNNING_GAMES_CHANGE", removed: [fakeGame], added: [], games: [] });
                        FluxDispatcher.unsubscribe("QUESTS_SEND_HEARTBEAT_SUCCESS", fn);
                        resolve();
                    }
                };
                FluxDispatcher.subscribe("QUESTS_SEND_HEARTBEAT_SUCCESS", fn);
            });
            results.push("DONE:" + questName);

        } else if (taskName === "STREAM_ON_DESKTOP") {
            let realFunc = ApplicationStreamingStore.getStreamerActiveStreamMetadata;
            ApplicationStreamingStore.getStreamerActiveStreamMetadata = () => ({ id: applicationId, pid, sourceName: null });
            await new Promise(resolve => {
                let fn = data => {
                    let progress = quest.config.configVersion === 1 ? data.userStatus.streamProgressSeconds : Math.floor(data.userStatus.progress.STREAM_ON_DESKTOP.value);
                    if (progress >= secondsNeeded) {
                        ApplicationStreamingStore.getStreamerActiveStreamMetadata = realFunc;
                        FluxDispatcher.unsubscribe("QUESTS_SEND_HEARTBEAT_SUCCESS", fn);
                        resolve();
                    }
                };
                FluxDispatcher.subscribe("QUESTS_SEND_HEARTBEAT_SUCCESS", fn);
            });
            results.push("DONE:" + questName);

        } else if (taskName === "PLAY_ACTIVITY") {
            const channelId = ChannelStore.getSortedPrivateChannels()[0]?.id ?? Object.values(GuildChannelStore.getAllGuilds()).find(x => x != null && x.VOCAL.length > 0).VOCAL[0].channel.id;
            const streamKey = `call:${channelId}:1`;
            while (true) {
                const res = await api.post({ url: `/quests/${quest.id}/heartbeat`, body: { stream_key: streamKey, terminal: false } });
                const progress = res.body.progress.PLAY_ACTIVITY.value;
                await new Promise(resolve => setTimeout(resolve, 20 * 1000));
                if (progress >= secondsNeeded) {
                    await api.post({ url: `/quests/${quest.id}/heartbeat`, body: { stream_key: streamKey, terminal: true } });
                    break;
                }
            }
            results.push("DONE:" + questName);
        }

        await doJob();
    };

    await doJob();
    return results.join("|");
})()
"""


def main():
    show_the_banner()

    if not is_discord_even_open():
        print(paint("red", "  discord is not open, open it first"))
        print()
        input("  press enter to exit...")
        sys.exit(1)

    if not is_debug_port_open():
        ok = nuke_discord_and_relaunch()
        if not ok:
            print(paint("red", "  couldnt find discord.exe to relaunch"))
            print()
            input("  press enter to exit...")
            sys.exit(1)
        print(paint("yellow", "  waiting for discord to load..."))
        for i in range(12):
            time.sleep(1)
            if is_debug_port_open():
                break
        else:
            print(paint("red", "  discord took too long to load, try again"))
            print()
            input("  press enter to exit...")
            sys.exit(1)

    print(paint("green",  "  discord is ready"))
    print()
    print(paint("bold",   "  go to discord and click the quest you want"))
    print(paint("dim",    "  enroll it so it shows 0% then come back here"))
    print()
    input(paint("yellow", "  press enter when the quest is at 0%... "))
    print()
    print(paint("cyan",   "  running..."))

    the_result, the_error = run_js_in_discord(the_quest_js_to_inject)
    print()

    if the_error:
        print(paint("red", f"  something went wrong: {the_error}"))
    elif the_result is None:
        print(paint("red", "  got no response from discord"))
    else:
        raw_value = the_result.get("result", {}).get("value", "")
        if raw_value == "NO_QUESTS":
            print(paint("yellow", "  no enrolled quests found"))
            print(paint("dim",    "  make sure you clicked the quest in discord first"))
        elif raw_value:
            finished_quests = [q.replace("DONE:", "") for q in str(raw_value).split("|") if q.startswith("DONE:")]
            for done_quest_name in finished_quests:
                print(paint("green", f"  quest completed: {done_quest_name}"))
        else:
            print(paint("yellow", f"  unexpected result: {the_result}"))

    print()
    input("  press enter to exit...")


if __name__ == "__main__":
    main()
