using System;

namespace TribeObserver
{
    public static class WorldSaveValidator
    {
        public static bool IsValid(CivilizationWorld world, bool allowLegacy = false)
        {
            if (world == null || (world.SaveVersion != 3 && !(allowLegacy && world.SaveVersion == 2)) || world.Width < 2 || world.Width > 512 || world.Height < 2 || world.Height > 512 ||
                world.Cells == null || world.Cells.Length != world.Width * world.Height || world.Citizens == null ||
                world.Settlements == null || world.History == null || world.CellSize <= 0 || !Finite(world.CellSize) ||
                !Finite(world.Time) || world.Time < 0 || world.CitizenCursor < 0 ||
                (world.Citizens.Count > 0 && world.CitizenCursor >= world.Citizens.Count)) return false;
            if (!Finite(world.SocietyClock) || world.SocietyClock < 0 || world.SocietyClock >= 5 ||
                !Finite(world.GrowthClock) || world.GrowthClock < 0 || world.GrowthClock >= 30) return false;
            foreach (var cell in world.Cells)
            {
                if (cell == null || !Finite(cell.Height) || cell.Food < 0) return false;
                var tree = cell.Tree;
                if (tree != null && (!cell.Walkable || tree.WoodRemaining < 0 || tree.WoodRemaining > 20 ||
                    !Finite(tree.WorkRemaining) || tree.WorkRemaining < 0 || tree.WorkRemaining > TreeData.FellingWork ||
                    (tree.Stage == TreeStage.Standing && tree.WoodRemaining != 20))) return false;
            }
            for (int i = 0; i < world.Citizens.Count; i++)
            {
                var p = world.Citizens[i];
                if (p == null || p.Id != i || p.Appearance < 0 || p.Appearance > 2 || !Cell(world, p.Cell) ||
                    p.Settlement < -1 || p.Settlement >= world.Settlements.Count || p.Route == null ||
                    p.RouteIndex < 0 || p.RouteIndex > p.Route.Count || p.Food < 0 || p.Wood < 0 ||
                    !Finite(p.X) || !Finite(p.Z) || !Finite(p.Hunger) || p.Hunger < 0 || p.Hunger > 1 ||
                    !Finite(p.Work) || !Finite(p.Contribution) || !Enum.IsDefined(typeof(CitizenActivity), p.Activity) ||
                    !Enum.IsDefined(typeof(CitizenActivity), p.ArrivalActivity)) return false;
                foreach (int at in p.Route) if (!Cell(world, at) || !world.Cells[at].Walkable) return false;
            }
            var memberships = new int[world.Citizens.Count];
            for (int i = 0; i < world.Settlements.Count; i++)
            {
                var s = world.Settlements[i];
                if (s == null || s.Id != i || !Cell(world, s.Cell) || s.Members == null || s.Members.Count == 0 ||
                    s.Timber < 0 || s.Food < 0 || s.Shelters < 0 || !Finite(s.Construction) || s.Construction < 0 ||
                    !Finite(s.FoundedAt) || !Finite(s.LastElection) || s.Leader < -1 ||
                    (s.Leader >= 0 && !s.Members.Contains(s.Leader))) return false;
                foreach (int member in s.Members)
                {
                    if (member < 0 || member >= memberships.Length || world.Citizens[member].Settlement != i || ++memberships[member] > 1) return false;
                }
            }
            foreach (var p in world.Citizens) if (p.Settlement >= 0 && memberships[p.Id] != 1) return false;
            if (world.SaveVersion == 2) return true;
            if (world.ShelterSites == null) return false;
            var completed = new int[world.Settlements.Count];
            var active = new int[world.Settlements.Count];
            for (int i = 0; i < world.ShelterSites.Count; i++)
            {
                var site = world.ShelterSites[i];
                if (site == null || site.Id != i || site.Settlement < 0 || site.Settlement >= completed.Length ||
                    !Cell(world, site.Cell) || !Cell(world, site.WorkCell) || !world.Cells[site.Cell].Walkable ||
                    !world.Cells[site.WorkCell].Walkable || world.Cells[site.Cell].Tree != null ||
                    site.DeliveredTimber < 0 || site.DeliveredTimber > ShelterConstruction.TimberCost ||
                    !Finite(site.LegacyWork) || site.LegacyWork < 0 || site.LegacyWork >= ShelterConstruction.RequiredWork ||
                    !Finite(site.Work) || site.Work < 0 || site.Work > ShelterConstruction.RequiredWork ||
                    (site.Work > 0 && site.DeliveredTimber != ShelterConstruction.TimberCost)) return false;
                int dx = Math.Abs(site.Cell % world.Width - site.WorkCell % world.Width);
                int dz = Math.Abs(site.Cell / world.Width - site.WorkCell / world.Width);
                if (dx + dz != 1) return false;
                for (int j = 0; j < i; j++)
                {
                    var other = world.ShelterSites[j];
                    if (Math.Abs(site.Cell % world.Width - other.Cell % world.Width) <= 1 &&
                        Math.Abs(site.Cell / world.Width - other.Cell / world.Width) <= 1) return false;
                }
                if (site.Complete) completed[site.Settlement]++;
                else if (++active[site.Settlement] > 1) return false;
            }
            for (int i = 0; i < completed.Length; i++)
                if (completed[i] != world.Settlements[i].Shelters) return false;
            return true;
        }
        static bool Cell(CivilizationWorld world, int index) => index >= 0 && index < world.Cells.Length;
        static bool Finite(float value) => !float.IsNaN(value) && !float.IsInfinity(value);
    }
}
