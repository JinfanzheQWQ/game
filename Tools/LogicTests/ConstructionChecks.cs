using System;
using System.Linq;
using System.Text.Json;
using TribeObserver;

static class ConstructionChecks
{
    static CivilizationWorld Fixture(int timber = 8)
    {
        var cells = Enumerable.Range(0, 225).Select(_ => new WorldCell { Walkable = true, Food = 20 }).ToArray();
        var world = new CivilizationWorld(15, 15, 5, cells);
        var home = new SettlementData { Id = 0, Cell = 112, Timber = timber };
        world.Settlements.Add(home);
        for (int i = 0; i < 3; i++)
        {
            world.AddCitizen(home.Cell, i); var p = world.Citizens[i];
            p.Settlement = 0; p.Food = 6; p.Activity = CitizenActivity.Resting; home.Members.Add(i);
        }
        return world;
    }
    public static void Run(Action<bool,string> check)
    {
        var empty = Fixture(0);
        for (int i=0;i<100;i++) empty.Tick(.2f);
        check(empty.ShelterSites.Count==0,"No timber means no free construction site or shelter");
        var world=Fixture(); world.Tick(.2f);
        check(world.ShelterSites.Count==1 && world.Settlements[0].Shelters==0,"Residents reserve exactly one unfinished plot");
        var site=world.ShelterSites[0];
        check(site.Cell!=world.Settlements[0].Cell && site.WorkCell!=site.Cell,"Work site and entrance are explicit persistent cells");
        check(site.Work==0 && site.DeliveredTimber==0 && world.Citizens.Sum(p=>p.Wood)>0,"Materials remain on carriers while walking to the site");
        for(int i=0;i<200 && site.DeliveredTimber<8;i++) world.Tick(.2f);
        check(site.DeliveredTimber==8 && world.Settlements[0].Timber==0 && world.Citizens.Sum(p=>p.Wood)==0,"Two deliveries conserve the eight construction timbers");
        check(site.Work<18 && world.Settlements[0].Shelters==0,"Delivered timber alone cannot instantly build a shelter");
        var options=new JsonSerializerOptions{IncludeFields=true};
        var restored=JsonSerializer.Deserialize<CivilizationWorld>(JsonSerializer.Serialize(world,options),options);
        check(WorldSaveValidator.IsValid(restored) && restored.ShelterSites[0].Cell==site.Cell && restored.ShelterSites[0].Work==site.Work,
            "Partial construction and exact plot survive a save roundtrip");
        foreach(var p in world.Citizens) {p.Cell=world.Settlements[0].Cell;p.Activity=CitizenActivity.Building;}
        float before=site.Work;world.Tick(.2f);
        check(site.Work==before,"Remote builders cannot contribute labour");
        for(int i=0;i<300;i++)world.Tick(.2f);
        check(site.Complete && world.Settlements[0].Shelters==1 && world.ShelterSites.Count==1,"Concurrent workers finish once without excess shelters");
        check(WorldSaveValidator.IsValid(world),"Constructed world satisfies persistent building invariants");
        restored.ShelterSites[0].DeliveredTimber=9;
        check(!WorldSaveValidator.IsValid(restored),"Overfilled building materials are rejected on load");
        var blocked=Fixture();foreach(var c in blocked.Cells)c.Tree=new TreeData();
        check(!ShelterConstruction.TryPlan(blocked,blocked.Settlements[0],out _),"Plots cannot overwrite trees");
        foreach(var c in blocked.Cells){c.Tree=null;c.Walkable=false;}blocked.Cells[112].Walkable=true;
        check(!ShelterConstruction.TryPlan(blocked,blocked.Settlements[0],out _),"Plots cannot occupy water or inaccessible shoreline");
        var legacy=Fixture(8);legacy.SaveVersion=2;legacy.Settlements[0].Shelters=2;legacy.Settlements[0].Construction=5;
        check(WorldSaveMigration.TryUpgrade(legacy) && WorldSaveValidator.IsValid(legacy),"Legacy world upgrades to explicit safe building plots");
        check(legacy.ShelterSites.Count==3 && legacy.ShelterSites.Count(s=>s.Complete)==2 && legacy.Settlements[0].Timber==8 && legacy.ShelterSites[2].LegacyWork==5,
            "Migration preserves completed houses, unspent stock and previous labour");
        var corrupt=Fixture();corrupt.SaveVersion=99;
        check(!WorldSaveMigration.TryUpgrade(corrupt),"Unknown future save versions are never silently downgraded");
    }
}
