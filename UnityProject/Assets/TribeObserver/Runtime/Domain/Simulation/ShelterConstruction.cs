using System;

namespace TribeObserver
{
    [Serializable] public sealed class ShelterData
    {
        public int Id, Settlement, Cell, WorkCell, DeliveredTimber;
        public float Work, LegacyWork; // Unfunded v2 labour; released after the first physical material delivery.
        public bool Complete => Work >= ShelterConstruction.RequiredWork;
        public int Stage => Complete ? 3 : Work >= 6 ? 2 : DeliveredTimber >= ShelterConstruction.TimberCost ? 1 : 0;
    }

    /// <summary>Owns plot reservation, physical material delivery and on-site labour. No rendering dependency.</summary>
    public static class ShelterConstruction
    {
        public const int TimberCost = 8;
        public const float RequiredWork = 18;

        public static ShelterData Active(CivilizationWorld world, int settlement)
        {
            foreach (var site in world.ShelterSites)
                if (site.Settlement == settlement && !site.Complete) return site;
            return null;
        }

        public static bool Assign(CivilizationWorld world, CitizenData citizen, SettlementData home)
        {
            var site = Active(world, home.Id);
            if (site == null)
            {
                if (home.Timber < TimberCost || world.Time < home.NextPlotSearch) return false;
                if (!TryPlan(world, home, out site)) { home.NextPlotSearch = world.Time + 5; return false; }
                world.ShelterSites.Add(site); world.StructureRevision++;
                world.Record(site.Cell, "居民选定空地，开始搬运住所所需的木料。");
            }
            int inTransit = 0;
            foreach (int id in home.Members)
            {
                var other = world.Citizens[id];
                if (other.Activity == CitizenActivity.DeliveringMaterials ||
                    (other.Activity == CitizenActivity.Walking && other.ArrivalActivity == CitizenActivity.DeliveringMaterials))
                    inTransit += other.Wood;
            }
            int missing = TimberCost - site.DeliveredTimber - inTransit;
            if (missing > 0)
            {
                if (home.Timber == 0) return false;
                if (citizen.Cell != home.Cell) return world.SetDestination(citizen, home.Cell, CitizenActivity.Resting);
                if (!world.SetDestination(citizen, site.WorkCell, CitizenActivity.DeliveringMaterials)) return false;
                int amount = Math.Min(WoodHarvestSystem.CarryCapacity, Math.Min(missing, home.Timber));
                home.Timber -= amount; citizen.Wood += amount;
                return true;
            }
            return world.SetDestination(citizen, site.WorkCell, CitizenActivity.Building);
        }

        public static void Tick(CivilizationWorld world, CitizenData citizen, SettlementData home, float dt)
        {
            var site = home == null ? null : Active(world, home.Id);
            if (site == null || citizen.Cell != site.WorkCell)
            { citizen.Activity = CitizenActivity.Resting; return; }
            if (citizen.Activity == CitizenActivity.DeliveringMaterials)
            {
                int amount = Math.Min(citizen.Wood, TimberCost - site.DeliveredTimber);
                citizen.Wood -= amount; site.DeliveredTimber += amount;
                citizen.Contribution += amount;
                citizen.Activity = CitizenActivity.Building;
                world.StructureRevision++; return;
            }
            if (citizen.Hunger < .3f && citizen.Food == 0)
            { citizen.Activity = CitizenActivity.SeekingFood; return; }
            if (site.DeliveredTimber < TimberCost) { citizen.Activity = CitizenActivity.Resting; return; }
            int oldStage = site.Stage;
            if (site.LegacyWork > 0) { site.Work = Math.Min(RequiredWork, site.LegacyWork); site.LegacyWork = 0; }
            site.Work = Math.Min(RequiredWork, site.Work + dt);
            citizen.Contribution += dt * .1f;
            if (site.Stage != oldStage) world.StructureRevision++;
            if (!site.Complete) return;
            home.Shelters++; citizen.Activity = CitizenActivity.Resting;
            world.Record(site.Cell, "居民送齐木料、合作施工，建起第 " + home.Shelters + " 间住所。");
        }

        public static bool TryPlan(CivilizationWorld world, SettlementData home, out ShelterData site)
        {
            site = null;
            int cx = home.Cell % world.Width, cz = home.Cell / world.Width;
            // Bounded, stable ring search: one active site per group, and no per-frame allocation.
            for (int ring = 1; ring <= 12; ring++)
            for (int dz = -ring; dz <= ring; dz++)
            for (int dx = -ring; dx <= ring; dx++)
            {
                if (Math.Max(Math.Abs(dx), Math.Abs(dz)) != ring) continue;
                int x = cx + dx, z = cz + dz;
                if (x < 1 || z < 1 || x >= world.Width - 1 || z >= world.Height - 1) continue;
                int cell = z * world.Width + x;
                if (!Suitable(world, cell)) continue;
                int workCell = cell + (Math.Abs(dx) >= Math.Abs(dz) ? (dx > 0 ? -1 : 1) : (dz > 0 ? -world.Width : world.Width));
                // A local access cell is part of the reservation. Full routing still uses the shared path budget.
                if (!world.Cells[workCell].Walkable || world.Cells[workCell].Tree != null) continue;
                if (home.PlanningRoute == null) home.PlanningRoute = new System.Collections.Generic.List<int>();
                if (!world.Pathfinder.ToCell(home.Cell, workCell, home.PlanningRoute, world.Cells.Length))
                {
                    if (world.Pathfinder.RemainingBudget == 0) return false;
                    continue;
                }
                site = new ShelterData { Id = world.ShelterSites.Count, Settlement = home.Id, Cell = cell, WorkCell = workCell };
                return true;
            }
            return false;
        }

        public static bool Suitable(CivilizationWorld world, int cell)
        {
            int x = cell % world.Width, z = cell / world.Width;
            if (x <= 0 || z <= 0 || x >= world.Width - 1 || z >= world.Height - 1) return false;
            var ground = world.Cells[cell];
            if (!ground.Walkable || ground.Tree != null) return false;
            for (int dz = -1; dz <= 1; dz++)
            for (int dx = -1; dx <= 1; dx++)
            {
                var neighbour = world.Cells[cell + dz * world.Width + dx];
                if (!neighbour.Walkable || Math.Abs(neighbour.Height - ground.Height) > .65f) return false;
            }
            foreach (var s in world.Settlements) if (s.Cell == cell) return false;
            foreach (var other in world.ShelterSites)
                if (Math.Abs(other.Cell % world.Width - x) <= 1 && Math.Abs(other.Cell / world.Width - z) <= 1) return false;
            return true;
        }
    }
}
