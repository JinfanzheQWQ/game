using System;

namespace TribeObserver
{
    /// <summary>Harvest work is shared on the tree; each unit of timber can be collected only once.</summary>
    public static class WoodHarvestSystem
    {
        public const int CarryCapacity = 4;
        public const float PickupWork = .8f;

        public static void Tick(CivilizationWorld world, CitizenData person, float deltaTime)
        {
            // Work is only allowed after path traversal has finished at the target resource cell.
            if (person.Activity != CitizenActivity.GatheringWood && person.Activity != CitizenActivity.CollectingWood) return;
            if (person.Cell < 0 || person.Cell >= world.Cells.Length) return;
            float dx = person.X - world.CellX(person.Cell), dz = person.Z - world.CellZ(person.Cell);
            if (dx * dx + dz * dz > .01f) return;
            var tree = world.Cells[person.Cell].Tree;
            if (tree == null || tree.Stage == TreeStage.Stump || person.Wood >= CarryCapacity)
            { person.Work = 0; person.Activity = CitizenActivity.Resting; return; }
            if (person.Hunger < .25f && person.Food == 0)
            { person.Work = 0; person.Activity = CitizenActivity.SeekingFood; return; }

            if (tree.Stage == TreeStage.Standing)
            {
                person.Activity = CitizenActivity.GatheringWood;
                tree.WorkRemaining = Math.Max(0, tree.WorkRemaining - deltaTime);
                if (tree.Stage == TreeStage.Felled)
                {
                    person.Work = 0;
                    person.Activity = CitizenActivity.CollectingWood;
                    world.NotifyTreeChanged(person.Cell);
                }
                return; // Felling never teleports timber into anyone's inventory.
            }

            person.Activity = CitizenActivity.CollectingWood;
            person.Work += deltaTime;
            while (person.Work >= PickupWork && tree.WoodRemaining > 0 && person.Wood < CarryCapacity)
            {
                person.Work -= PickupWork;
                tree.WoodRemaining--;
                person.Wood++;
                world.NotifyTreeChanged(person.Cell);
            }
            if (person.Wood >= CarryCapacity || tree.WoodRemaining == 0)
            { person.Work = 0; person.Activity = CitizenActivity.Resting; }
        }
    }
}
