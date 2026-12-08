using System.Collections.Generic;

namespace TribeObserver
{
    /// <summary>Upgrades the loaded copy only. Failure leaves the current world and stored legacy bytes untouched.</summary>
    public static class WorldSaveMigration
    {
        public static bool TryUpgrade(CivilizationWorld world)
        {
            if (world == null) return false;
            if (world.SaveVersion == 3) return true;
            if (world.SaveVersion != 2 || !WorldSaveValidator.IsValid(world, true)) return false;
            world.ShelterSites = new List<ShelterData>();
            foreach (var home in world.Settlements)
            {
                // Legacy buildings had only a count. Assign safe plots without charging their timber twice.
                for (int i = 0; i < home.Shelters; i++)
                {
                    if (!ShelterConstruction.TryPlan(world, home, out var site)) return false;
                    site.DeliveredTimber = ShelterConstruction.TimberCost;
                    site.Work = ShelterConstruction.RequiredWork;
                    world.ShelterSites.Add(site);
                }
                if (home.Construction > 0)
                {
                    if (!ShelterConstruction.TryPlan(world, home, out var site)) return false;
                    // Old work had not spent timber yet. Preserve it; require physical delivery before more labour.
                    site.Work = 0;
                    site.LegacyWork = home.Construction;
                    world.ShelterSites.Add(site);
                }
                home.Construction = 0;
            }
            foreach (var citizen in world.Citizens)
            {
                if (citizen.Activity == CitizenActivity.Building || citizen.ArrivalActivity == CitizenActivity.Building)
                {
                    citizen.Activity = citizen.ArrivalActivity = CitizenActivity.Resting;
                    citizen.Route.Clear(); citizen.RouteIndex = 0; citizen.Target = -1;
                }
            }
            world.SaveVersion = 3; world.StructureRevision++;
            return true;
        }
    }
}
