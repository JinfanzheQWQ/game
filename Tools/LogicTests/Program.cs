using System;
using System.Linq;
using System.Text.Json;
using System.Collections.Generic;
using System.Diagnostics;
using TribeObserver;

static class Program
{
    sealed class MemoryStore : IWorldStore
    {
        string json;
        readonly JsonSerializerOptions options = new JsonSerializerOptions { IncludeFields = true };
        public void Save(CivilizationWorld world) => json = JsonSerializer.Serialize(world, options);
        public bool TryLoad(out CivilizationWorld world)
        { world = json == null ? null : JsonSerializer.Deserialize<CivilizationWorld>(json, options); return world != null; }
    }
    static int checks;
    static void Require(bool condition, string message)
    { checks++; if (!condition) throw new Exception(message); }
    static void Near(float value, float expected, string message, float tolerance = .001f)
        => Require(Math.Abs(value - expected) < tolerance, message + " (" + value + ")");

    static CivilizationWorld NewWorld(int size)
    {
        var cells = Enumerable.Range(0, size * size).Select(i => new WorldCell { Walkable = true, Food = 20, Tree = i % 4 == 0 ? new TreeData() : null }).ToArray();
        return new CivilizationWorld(size, size, 5, cells);
    }

    static void Main()
    {
        HarvestChecks.Run(Require);
        ConstructionChecks.Run(Require);
        var camera = new SandboxCameraState();
        camera.Validate(); camera.SetFocus(25, -14);
        camera.Orbit(720 + 45, 999);
        Near(camera.Yaw, 45, "Yaw wraps through repeated full rotations");
        Near(camera.Pitch, camera.MaxPitch, "Pitch cannot flip camera");
        Near(camera.FocusX, 25, "Orbit preserves current focus X");
        Near(camera.FocusZ, -14, "Orbit preserves current focus Z");
        camera.Orbit(-1080 - 100, -999);
        Near(camera.Yaw, 305, "Negative full rotations wrap");
        Near(camera.Pitch, camera.MinPitch, "Minimum ground viewing angle enforced");
        camera.Pan(10000, -10000);
        Near(camera.FocusX, camera.MaxX, "Pan clamps east edge");
        Near(camera.FocusZ, camera.MinZ, "Pan clamps south edge");
        camera.Zoom(1000); Near(camera.Distance, camera.MinDistance, "Pinch zoom near limit");
        camera.Zoom(-1000); Near(camera.Distance, camera.MaxDistance, "Pinch zoom far limit");
        camera.Distance = 100; camera.Zoom(.4f); camera.Zoom(-.4f);
        Near(camera.Distance, 100, "Inverse pinch returns same zoom");
        Near(SandboxCameraState.SignedAngleDelta(179, -179), 2, "Two-finger crossing angle seam stays smooth");
        Near(SandboxCameraState.SignedAngleDelta(-179, 179), -2, "Reverse angle seam stays smooth");
        camera.Zoom(float.NaN); camera.Pan(float.PositiveInfinity, 0); camera.Orbit(float.NaN, 0);
        Require(!float.IsNaN(camera.Distance + camera.Yaw + camera.FocusX), "Invalid input cannot corrupt camera");

        var isolated = NewWorld(7);
        for (int z = 0; z < 7; z++) isolated.Cells[z * 7 + 3].Walkable = false;
        Require(isolated.FindPath(0, 6, 49) == null, "Residents cannot walk across river without a route");
        isolated.Cells[3 * 7 + 3].Walkable = true;
        var route = isolated.FindPath(0, 6, 49);
        Require(route != null && route.Count == 12, "Route uses actual crossing");
        Require(route.All(cell => isolated.Cells[cell].Walkable), "Every route cell is walkable");
        isolated.Cells[3 * 7 + 3].Height = 50;
        Require(isolated.FindPath(0, 6, 49) == null, "Steep cliff cannot act as a bridge");

        var world = NewWorld(24);
        for (int i = 0; i < 12; i++) world.AddCitizen(11 * 24 + 9 + i % 4 + (i / 4) * 24, i % 3);
        Require(world.Settlements.Count == 0, "Initial world has no predefined settlement, house or leader");
        for (int i = 0; i < 3000; i++) world.Tick(.2f);
        Require(world.Settlements.Count > 0, "Cooperation forms a settlement");
        Require(world.Settlements.Sum(s => s.Shelters) > 0, "Gathered materials and labour create shelters");
        Require(world.Settlements.Any(s => s.Leader >= 0), "Residents elect a leader");
        Require(world.Settlements.Any(s => s.SharedGranary), "Residents adopt a shared grain policy");
        Require(world.History.Any(e => e.Text.Contains("住所")), "Construction is observable in history");
        Require(world.Cells.All(c => c.Food >= 0 && c.Wood >= 0), "Natural resources never become negative");
        Require(world.Citizens.All(p => p.Food >= 0 && p.Wood >= 0 && p.Hunger >= 0 && p.Hunger <= 1), "Citizen inventories and hunger remain valid");
        Require(world.Settlements.All(s => s.Timber >= 0 && s.Food >= 0 && s.Construction >= 0), "Shared stocks remain valid");
        Require(world.Settlements.All(s => s.Leader < 0 || s.Members.Contains(s.Leader)), "Only a member can lead a settlement");
        Require(world.Citizens.All(p => p.Settlement < 0 || world.Settlements[p.Settlement].Members.Contains(p.Id)), "Membership stays consistent");
        var options = new JsonSerializerOptions { IncludeFields = true };
        var restored = JsonSerializer.Deserialize<CivilizationWorld>(JsonSerializer.Serialize(world, options), options);
        Require(restored.Citizens.Count == world.Citizens.Count && restored.Settlements.Count == world.Settlements.Count, "World data survives serialization");
        var treasury = restored.Settlements.First(s => s.SharedGranary);
        var hungry = restored.Citizens[treasury.Members[0]];
        foreach (var p in restored.Citizens) p.Food = Math.Min(p.Food, 3);
        treasury.Food = 8; hungry.Food = 0; hungry.Cell = treasury.Cell; hungry.Hunger = .8f; hungry.Activity = CitizenActivity.Resting;
        restored.Tick(.2f);
        Require(hungry.Food > 0 && treasury.Food < 8, "Grain policy actually transfers food to members");
        treasury.SharedGranary = false; treasury.Food = 8; hungry.Food = 0; hungry.Activity = CitizenActivity.Resting;
        restored.Tick(.2f);
        Require(treasury.Food == 8, "Without policy there is no automatic communal withdrawal");
        var empty = NewWorld(8);
        foreach (var c in empty.Cells) { c.Food = 0; c.Tree = null; }
        for (int i = 0; i < 6; i++) empty.AddCitizen(20 + i, i % 3);
        for (int i = 0; i < 1000; i++) empty.Tick(.2f);
        Require(empty.Settlements.Count == 0, "No resources means no magic settlement or timed upgrade");
        Require(WorldSaveValidator.IsValid(world), "Produced world satisfies the load contract");
        var store = new MemoryStore();
        var session = new SimulationSession(NewWorld(8), store);
        for (int i = 0; i < 10; i++) session.Advance(.02f);
        Near(session.World.Time, .2f, "Fixed-step time is independent of render frame count");
        session.SetSpeed(0); session.Advance(1);
        Near(session.World.Time, .2f, "Pause freezes simulation");
        session.SetSpeed(3); int catchupTicks = session.Advance(120);
        Require(catchupTicks <= 4, "Returning from background does not run unbounded catch-up");
        session.Save(); float savedTime = session.World.Time;
        session.Advance(.2f);
        Require(session.Load(), "Application loads through the storage interface");
        Near(session.World.Time, savedTime, "Load restores saved simulation time");
        var invalid = NewWorld(8); invalid.CitizenCursor = -1;
        Require(!WorldSaveValidator.IsValid(invalid), "Corrupt cursor is rejected at load boundary");
        var searchWorld = NewWorld(64);
        var search = new GridPathfinder(searchWorld); var reusableRoute = new List<int>(256);
        search.BeginTick(64);
        Require(!search.ToCell(0, 4095, reusableRoute, 4096) && search.VisitedThisTick <= 64,
            "A distant query respects its shared search budget");
        for (int i = 0; i < 100; i++) { search.BeginTick(4096); search.ToCell(0, 2047, reusableRoute, 4096); }
        long before = GC.GetAllocatedBytesForCurrentThread();
        for (int i = 0; i < 1000; i++) { search.BeginTick(4096); search.ToCell(0, 2047, reusableRoute, 4096); }
        long allocated = GC.GetAllocatedBytesForCurrentThread() - before;
        Require(allocated == 0, "Warmed pathfinding reuses buffers without managed allocations");
        var benchmark = NewWorld(120);
        for (int i = 0; i < 240; i++) benchmark.AddCitizen((40 + i / 20) * 120 + 40 + i % 20, i % 3);
        for (int i = 0; i < 100; i++) benchmark.Tick(.2f);
        var watch = Stopwatch.StartNew();
        before = GC.GetAllocatedBytesForCurrentThread();
        for (int i = 0; i < 500; i++) benchmark.Tick(.2f);
        long simulationBytes = GC.GetAllocatedBytesForCurrentThread() - before;
        watch.Stop();
        Require(WorldSaveValidator.IsValid(benchmark), "Larger population retains valid state");
        Console.WriteLine("Performance sample (.NET Release, 120x120 grid, 240 residents, 100 warmup ticks): " +
            watch.Elapsed.TotalMilliseconds.ToString("F2") + " ms / 500 ticks, " + simulationBytes + " managed bytes; pathfinding sample: " + allocated + " bytes / 1000 searches.");
        Console.WriteLine("PASS: " + checks + " checks. Camera state, navigation, emergence, voting, grain rules and persistence data.");
        Console.WriteLine("Simulated 600 seconds: people=" + world.Citizens.Count + ", settlements=" + world.Settlements.Count +
            ", shelters=" + world.Settlements.Sum(s => s.Shelters) + ", leaders=" + world.Settlements.Count(s => s.Leader >= 0));
        Console.WriteLine("These checks do not validate Unity compilation, rendering or real device gestures.");
    }
}
