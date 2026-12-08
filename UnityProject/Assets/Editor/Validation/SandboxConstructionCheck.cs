using System;
using System.IO;
using UnityEditor;
using UnityEngine;

namespace TribeObserver.EditorTools
{
    /// <summary>Observes actual Play progression; never inserts buildings or advances domain ticks directly.</summary>
    public static class SandboxConstructionCheck
    {
        static readonly bool[] seen = new bool[4];
        static bool delivered;
        static string Out => Path.GetFullPath("../Documentation/Validation/Runtime");

        public static void Reset()
        {
            Array.Clear(seen, 0, seen.Length); delivered = false;
            File.WriteAllText(Out + "/construction-stages.csv", "time,site,stage,deliveredTimber,labour\n");
        }

        public static void Observe(SandboxSimulation simulation)
        {
            var world = simulation.World;
            if (world.ShelterSites.Count == 0) return;
            var site = world.ShelterSites[0];
            var presenter = simulation.GetComponent<WorldConstructionPresenter>();
            presenter.Present(world);
            if (!seen[site.Stage])
            {
                seen[site.Stage] = true;
                Check(presenter.PresentedStage(site.Id) == site.Stage, "First real site's stage matches the rendered mesh: " + site.Stage);
                File.AppendAllText(Out + "/construction-stages.csv", FormattableString.Invariant($"{world.Time:F2},{site.Id},{site.Stage},{site.DeliveredTimber},{site.Work:F2}\n"));
                CaptureSite(world, site, "07-construction-stage" + site.Stage, 72, 35, 22);
                if (site.Complete)
                {
                    for (int angle = 0; angle < 4; angle++) CaptureSite(world, site, "08-completed-angle" + angle * 90, 55, angle * 90, 18);
                    CaptureSite(world, site, "09-settlement-context", 72, 35, 60);
                }
            }
            if (delivered) return;
            foreach (var materialSite in world.ShelterSites)
            {
                if (materialSite.Stage != 0 || materialSite.DeliveredTimber == 0) continue;
                delivered = true;
                Check(VisiblePiles(presenter, materialSite.Id) > 0, "Physically delivered timber appears at a real worksite before frame construction");
                CaptureSite(world, materialSite, "07-construction-delivered", 72, 35, 22);
                break;
            }
        }

        public static void Verify(SandboxSimulation simulation)
        {
            var presenter = simulation.GetComponent<WorldConstructionPresenter>();
            var world = simulation.World;
            Check(presenter.RenderedSiteCount == world.ShelterSites.Count, "Every persistent site has exactly one rendered holder");
            for (int stage = 0; stage < 4; stage++) Check(seen[stage], "Actual simulation displayed construction stage " + stage);
            CheckDeliveryFixture(presenter);
            foreach (var site in world.ShelterSites)
            {
                Check(presenter.PresentedStage(site.Id) == site.Stage, "Save/rebuild preserves stage at site " + site.Id);
                var holder = presenter.transform.Find("真实工地与住所/住所地块 " + site.Id);
                var target = new Vector3(world.CellX(site.WorkCell)-world.CellX(site.Cell), 0, world.CellZ(site.WorkCell)-world.CellZ(site.Cell)).normalized;
                Check(holder && Vector3.Dot(holder.forward, target) > .999f, "Entrance faces accessible work cell at site " + site.Id);
            }
        }

        static int VisiblePiles(WorldConstructionPresenter presenter, int siteId)
        {
            var holder = presenter.transform.Find("真实工地与住所/住所地块 " + siteId);
            int count = 0;
            foreach (Transform child in holder)
                if (child.name == "送达的木料" && child.gameObject.activeSelf) count++;
            return count;
        }

        static void CheckDeliveryFixture(WorldConstructionPresenter source)
        {
            // Explicit isolated fixture: a production delivery tick feeds the production presenter.
            // The observed sandbox, its save and its screenshots are not changed by this check.
            var cells = new WorldCell[9];
            for (int i = 0; i < cells.Length; i++) cells[i] = new WorldCell { Walkable = true };
            var world = new CivilizationWorld(3, 3, 5, cells);
            world.AddCitizen(3, 0);
            var home = new SettlementData { Id = 0, Cell = 3, Timber = 4 };
            home.Members.Add(0); world.Settlements.Add(home);
            var site = new ShelterData { Id = 0, Cell = 4, WorkCell = 3, Settlement = 0 };
            world.ShelterSites.Add(site);
            var citizen = world.Citizens[0];
            citizen.Settlement = 0; citizen.Wood = 4; citizen.Activity = CitizenActivity.DeliveringMaterials;
            var temporary = new GameObject("Isolated delivery presentation check");
            try
            {
                var view = temporary.AddComponent<WorldConstructionPresenter>();
                EditorUtility.CopySerialized(source, view);
                view.Bind(world, Terrain.activeTerrain);
                Check(VisiblePiles(view, 0) == 0, "Fixture: empty site displays no delivered wood");
                ShelterConstruction.Tick(world, citizen, home, .2f); view.Present(world);
                Check(site.DeliveredTimber == 4 && citizen.Wood == 0 && view.PresentedStage(0) == 0 && VisiblePiles(view, 0) == 1,
                    "Fixture: first actual delivery removes carried wood and displays one pile without building a frame");
                home.Timber -= 4; citizen.Wood = 4; citizen.Activity = CitizenActivity.DeliveringMaterials;
                ShelterConstruction.Tick(world, citizen, home, .2f); view.Present(world);
                Check(site.DeliveredTimber == 8 && view.PresentedStage(0) == 1 && VisiblePiles(view, 0) == 0,
                    "Fixture: second actual delivery changes to the frame and consumes the displayed piles");
            }
            finally { UnityEngine.Object.DestroyImmediate(temporary); }
        }

        static void CaptureSite(CivilizationWorld world, ShelterData site, string name, float pitch, float angle, float distance)
        {
            var camera = Camera.main;
            var previousPosition = camera.transform.position;
            var previousRotation = camera.transform.rotation;
            float x = world.CellX(site.Cell), z = world.CellZ(site.Cell);
            var point = new Vector3(x, Terrain.activeTerrain.SampleHeight(new Vector3(x,0,z)) + Terrain.activeTerrain.transform.position.y + 1, z);
            float yaw = Mathf.Atan2(world.CellX(site.WorkCell)-x, world.CellZ(site.WorkCell)-z)*Mathf.Rad2Deg + 180 + angle;
            try
            {
                camera.transform.rotation = Quaternion.Euler(pitch, yaw, 0);
                camera.transform.position = point - camera.transform.forward * distance;
                var hud = UnityEngine.Object.FindObjectOfType<SandboxHud>();
                hud.SelectGround(point); hud.SendMessage("Update");
                SandboxPlayCheck.Capture(name, 1280, 720, false);
                var detail = (TMPro.TMP_Text)new SerializedObject(hud).FindProperty("detail").objectReferenceValue;
                Check(detail.text.Contains(site.Complete ? "草棚住所" : "住所工地") && detail.text.Contains("送达木材"), "Ground inspection shows real construction data: " + name);
            }
            finally { camera.transform.SetPositionAndRotation(previousPosition, previousRotation); }
        }
        static void Check(bool condition, string label) => SandboxPlayCheck.Check(condition, label);
    }
}
