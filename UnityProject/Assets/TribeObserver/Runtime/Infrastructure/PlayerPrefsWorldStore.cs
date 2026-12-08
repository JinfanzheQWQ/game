using System;
using UnityEngine;

namespace TribeObserver
{
    /// <summary>Local prototype adapter. An explicit presence map preserves nullable resource cells through JsonUtility.</summary>
    public sealed class PlayerPrefsWorldStore : IWorldStore
    {
        const string Key = "tribe-observer-world-v4";
        const string LegacyKey = "tribe-observer-world-v3";
        [Serializable] sealed class Envelope
        {
            public int StorageVersion = 1;
            public CivilizationWorld World;
            public bool[] TreePresent;
        }
        public void Save(CivilizationWorld world)
        {
            var present = new bool[world.Cells.Length];
            for (int i = 0; i < present.Length; i++) present[i] = world.Cells[i].Tree != null;
            PlayerPrefs.SetString(Key, JsonUtility.ToJson(new Envelope { World = world, TreePresent = present }));
            PlayerPrefs.Save();
        }
        public bool TryLoad(out CivilizationWorld world)
        {
            world = null;
            string source = PlayerPrefs.HasKey(Key) ? Key : LegacyKey;
            if (!PlayerPrefs.HasKey(source)) return false;
            try
            {
                var data = JsonUtility.FromJson<Envelope>(PlayerPrefs.GetString(source));
                if (data == null || data.StorageVersion != 1 || data.World?.Cells == null ||
                    data.TreePresent == null || data.TreePresent.Length != data.World.Cells.Length) return false;
                for (int i = 0; i < data.TreePresent.Length; i++)
                {
                    if (data.World.Cells[i] == null) return false;
                    if (!data.TreePresent[i]) data.World.Cells[i].Tree = null;
                    else if (data.World.Cells[i].Tree == null) return false;
                }
                world = data.World; return true;
            }
            catch (ArgumentException) { return false; }
        }
    }
}
