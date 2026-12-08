using UnityEngine;
using TMPro;

namespace TribeObserver
{
    /// <summary>Reads the simulation at UI frequency; button commands target the application facade.</summary>
    public sealed class SandboxHud : MonoBehaviour
    {
        [SerializeField] SandboxSimulation simulation;
        [SerializeField] SandboxCameraController cameraController;
        [SerializeField] TMP_Text summary, clock, detail, history, feedback;
        [SerializeField] SandboxMinimap minimap;
        float refreshAt, feedbackUntil;
        int selectedCitizen = -1, selectedCell = -1;
        CivilizationWorld boundWorld;
        public int SelectedCitizen => selectedCitizen;

        void OnEnable() { if (cameraController) cameraController.GroundSelected += SelectGround; }
        void OnDisable() { if (cameraController) cameraController.GroundSelected -= SelectGround; }
        void Update()
        {
            var world = simulation.World;
            if (world == null || Time.unscaledTime < refreshAt) return;
            refreshAt = Time.unscaledTime + .25f;
            if (boundWorld != world)
            {
                boundWorld = world; selectedCell = selectedCitizen = -1;
                minimap.Bind(world, cameraController);
            }
            int shelters = 0, timber = 0;
            foreach (var group in world.Settlements) { shelters += group.Shelters; timber += group.Timber; }
            summary.text = $"{world.Citizens.Count} 位旅人   ·   {world.Settlements.Count} 个群落\n住所{shelters}　工地{world.ShelterSites.Count-shelters}　木材{timber}";
            clock.text = $"荒野纪事  /  {(int)(world.Time / 60):00}:{(int)(world.Time % 60):00}    " + (simulation.Speed == 0 ? "已暂停" : $"{simulation.Speed:0} 倍速");
            if (selectedCitizen >= 0 && selectedCitizen < world.Citizens.Count)
            {
                var p = world.Citizens[selectedCitizen];
                string job = ActivityName(p.Activity);
                if (p.Activity == CitizenActivity.Walking && p.Wood > 0)
                    job = p.ArrivalActivity == CitizenActivity.DeliveringMaterials ? "运送木料到工地" : "搬运木材回营地";
                detail.text = $"{p.Name}\n<size=18>{job}\n随身食物 {p.Food}  ·  木材 {p.Wood} / 4\n饱食 {(int)(p.Hunger * 100)}%  ·  贡献 {p.Contribution:0}</size>";
            }
            else if (selectedCell >= 0)
            {
                var cell = world.Cells[selectedCell]; var tree = cell.Tree;
                detail.text = tree == null ? "这片土地\n<size=18>" + (cell.Walkable ? "可通行的原野" : "水域或陡坡") + $"\n可采食物 {cell.Food}</size>" :
                    "林地资源\n<size=18>" + (tree.Stage == TreeStage.Standing ? $"立木 · 砍伐完成 {(1-tree.WorkRemaining / TreeData.FellingWork)*100:0}%" : tree.Stage == TreeStage.Felled ? "已经砍倒 · 等待搬运" : "树桩 · 木材已收集") + $"\n地面木材 {(tree.Stage == TreeStage.Standing ? 0 : tree.WoodRemaining)} / 20</size>";
                foreach (var site in world.ShelterSites)
                    if (site.Cell == selectedCell)
                    {
                        string stage = site.Stage == 0 ? "正在运送木料" : site.Stage == 1 ? "搭建木架" : site.Stage == 2 ? "铺设草顶" : "已经建成";
                        detail.text = $"{(site.Complete ? "草棚住所" : "住所工地")}\n<size=18>{stage}\n送达木材 {site.DeliveredTimber} / {ShelterConstruction.TimberCost}\n施工进度 {site.Work / ShelterConstruction.RequiredWork * 100:0}%</size>";
                        break;
                    }
            }
            else detail.text = "观察这片荒野\n<size=18>点击地图查看树木与工地\n点击「寻找旅人」观察个人\n居民会自行采集和发展</size>";
            if (world.History.Count == 0) history.text = "文明尚未留下记录。\n他们的第一步，从寻找食物开始。";
            else
            {
                var e = world.History[world.History.Count-1];
                history.text = $"<color=#8A6943>最近发生</color>   {e.Time / 60:0} 分\n{e.Text}";
            }
            if (Time.unscaledTime >= feedbackUntil) feedback.text = "拖动平移  ·  右键旋转  ·  滚轮缩放";
        }
        static string ActivityName(CitizenActivity a)
        {
            switch(a) {
                case CitizenActivity.GatheringFood:return "采集食物";
                case CitizenActivity.GatheringWood:return "砍伐树木";
                case CitizenActivity.CollectingWood:return "拾取地面木材";
                case CitizenActivity.Walking:return "前往目标地点";
                case CitizenActivity.DeliveringMaterials:return "给工地运送木料";
                case CitizenActivity.Building:return "协作搭建住所";
                case CitizenActivity.Resting:return "休息与规划";
                default:return "寻找食物";
            }
        }
        public void SelectGround(Vector3 point)
        {
            if (simulation.World == null) return;
            selectedCell = simulation.World.CellAt(point.x,point.z); selectedCitizen = -1; refreshAt = 0;
        }
        public void NextCitizen()
        {
            var world = simulation.World;if (world == null || world.Citizens.Count == 0) return;
            selectedCitizen = (selectedCitizen+1)%world.Citizens.Count;selectedCell = -1;
            var p = world.Citizens[selectedCitizen];cameraController.GoTo(new Vector3(p.X,0,p.Z),65);refreshAt = 0;
        }
        public void Pause() => simulation.SetSpeed(0);
        public void NormalSpeed() => simulation.SetSpeed(1);
        public void FastSpeed() => simulation.SetSpeed(3);
        public void Overview() { cameraController.GoTo(Vector3.zero,340); }
        public void Save() { try { simulation.Save(); Notify("世界已保存"); } catch(System.Exception e) { Notify("保存失败，请检查存储空间"); Debug.LogException(e); } }
        public void Load() { try { Notify(simulation.Load() ? "已恢复保存的世界" : "还没有可用存档"); } catch(System.Exception e) { Notify("读取失败，当前世界已保留"); Debug.LogException(e); } }
        void Notify(string message) { feedback.text=message;feedbackUntil=Time.unscaledTime+4; }
    }
}
