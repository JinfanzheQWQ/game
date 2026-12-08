using System;
using System.Linq;
using System.Text.Json;
using TribeObserver;

static class HarvestChecks
{
    public static void Run(Action<bool, string> check)
    {
        var cells = Enumerable.Range(0, 36).Select(_ => new WorldCell { Walkable = true }).ToArray();
        var world = new CivilizationWorld(6, 6, 5, cells);
        cells[14].Tree = new TreeData();
        world.AddCitizen(0, 0);
        var worker = world.Citizens[0];
        int changes = 0;
        world.TreeChanged += _ => changes++;
        world.Tick(.2f);
        check(worker.Activity == CitizenActivity.Walking && worker.Target == 14,
            "A resident finds and walks toward a specific standing tree");
        check(cells[14].Tree.WorkRemaining == TreeData.FellingWork && worker.Wood == 0,
            "Remote selection cannot damage a tree or award timber");
        for (int i = 0; i < 100 && worker.Activity == CitizenActivity.Walking; i++) world.Tick(.2f);
        check(worker.Cell == 14 && worker.Activity == CitizenActivity.GatheringWood,
            "Chopping starts only after the actual route is traversed");
        for (int i = 0; i < 10; i++) world.Tick(.2f);
        check(cells[14].Tree.WorkRemaining > 0 && cells[14].Tree.WorkRemaining < TreeData.FellingWork && worker.Wood == 0,
            "Partial chopping damages this tree and gives no premature timber");

        var options = new JsonSerializerOptions { IncludeFields = true };
        var restored = JsonSerializer.Deserialize<CivilizationWorld>(JsonSerializer.Serialize(world, options), options);
        check(WorldSaveValidator.IsValid(restored) && restored.Cells[14].Tree.WorkRemaining == cells[14].Tree.WorkRemaining,
            "Save restores partial tree damage at its original map cell");
        for (int i = 0; i < 100 && cells[14].Tree.Stage == TreeStage.Standing; i++) world.Tick(.2f);
        check(cells[14].Tree.Stage == TreeStage.Felled && worker.Wood == 0 && cells[14].Wood == 20,
            "A felled tree leaves real ground timber instead of directly filling inventory");
        check(changes == 1, "Felling notifies presentation once, even with no renderer attached");
        for (int i = 0; i < 40 && worker.Wood < WoodHarvestSystem.CarryCapacity; i++) world.Tick(.2f);
        check(worker.Wood == 4 && cells[14].Wood == 16,
            "Picking up timber respects carry capacity and conserves the ground pile");

        world.AddCitizen(14, 1);
        var second = world.Citizens[1];
        // Simulate two competing collectors on the final piece. Earlier 15 pieces were already hauled away.
        cells[14].Tree.WoodRemaining = 1;
        worker.Wood = second.Wood = 0;
        worker.Activity = second.Activity = CitizenActivity.CollectingWood;
        worker.Work = second.Work = WoodHarvestSystem.PickupWork - .1f;
        world.Tick(.2f);
        check(worker.Wood + second.Wood == 1 && cells[14].Wood == 0 && cells[14].Tree.Stage == TreeStage.Stump,
            "Two collectors cannot duplicate the final log or produce negative resources");
        for (int i = 0; i < 200; i++) world.Tick(.2f);
        check(cells[14].Tree.Stage == TreeStage.Stump && cells[14].Wood == 0,
            "A depleted tree stays depleted while the world advances offscreen");
        restored = JsonSerializer.Deserialize<CivilizationWorld>(JsonSerializer.Serialize(world, options), options);
        check(WorldSaveValidator.IsValid(restored) && restored.Cells[14].Tree.Stage == TreeStage.Stump,
            "Loading a save cannot resurrect a harvested tree");
        restored.Cells[14].Tree.WoodRemaining = -1;
        check(!WorldSaveValidator.IsValid(restored), "Corrupt negative tree inventory is rejected");

        var home = new SettlementData { Id = 0, Cell = 0 };
        world.Settlements.Add(home); home.Members.Add(worker.Id); worker.Settlement = 0;
        worker.Wood = 4; worker.Activity = CitizenActivity.Resting;
        world.Tick(.2f);
        check(worker.Activity == CitizenActivity.Walking && home.Timber == 0 && worker.Wood == 4,
            "Hauling keeps timber on the resident until they reach the settlement");
        for (int i = 0; i < 200 && home.Timber == 0; i++) world.Tick(.2f);
        check(home.Timber == 4 && worker.Wood == 0,
            "Timber enters settlement stock only after the return journey");
    }
}
