using System;
using System.IO;
using UnityEngine;

namespace TribeObserver.EditorTools
{
    public static class SandboxMigrationCheck
    {
        [Serializable] sealed class LegacyEnvelope
        {
            public int StorageVersion = 1;
            public CivilizationWorld World;
            public bool[] TreePresent;
        }
        public static void Run()
        {
            const string oldKey = "tribe-observer-world-v3", newKey = "tribe-observer-world-v4";
            bool hadOld = PlayerPrefs.HasKey(oldKey), hadNew = PlayerPrefs.HasKey(newKey);
            string oldValue = PlayerPrefs.GetString(oldKey), newValue = PlayerPrefs.GetString(newKey);
            int count = 0;
            Action<bool, string> check = (ok, label) => { if (!ok) throw new InvalidOperationException(label); count++; Debug.Log("[Migration] " + label); };
            try
            {
                var cells = new WorldCell[225];
                for (int i = 0; i < cells.Length; i++) cells[i] = new WorldCell { Walkable = true, Food = 20 };
                var world = new CivilizationWorld(15,15,5,cells) { SaveVersion = 2 };
                var home = new SettlementData { Id=0,Cell=112,Shelters=2,Construction=4,Timber=8 };
                world.Settlements.Add(home); world.AddCitizen(112,0); world.Citizens[0].Settlement=0; home.Members.Add(0);
                string legacy = JsonUtility.ToJson(new LegacyEnvelope { World=world,TreePresent=new bool[225] }).Replace("\"ShelterSites\":[],", "");
                PlayerPrefs.SetString(oldKey,legacy); PlayerPrefs.DeleteKey(newKey);
                var session = new SimulationSession(world,new PlayerPrefsWorldStore());
                check(session.Load(),"Real JsonUtility v2 envelope migrates through application boundary");
                check(session.World.SaveVersion==3 && session.World.ShelterSites.Count==3,"Migrated save contains explicit completed and partial plots");
                check(session.World.ShelterSites[2].LegacyWork==4 && session.World.Settlements[0].Timber==8,"Old labour and unspent timber are preserved");
                session.Save();
                check(PlayerPrefs.GetString(oldKey)==legacy,"Saving the new format preserves legacy bytes");
                check(session.Load() && session.World.ShelterSites.Count==3 && WorldSaveValidator.IsValid(session.World),"New v4 key roundtrips through Unity storage");
                string upgraded=PlayerPrefs.GetString(newKey);
                PlayerPrefs.SetString(newKey,upgraded.Replace("\"SaveVersion\":3","\"SaveVersion\":99"));
                var before=session.World;
                check(!session.Load() && ReferenceEquals(before,session.World),"Invalid newer save does not replace the current world or silently fall back");
                File.WriteAllText("../Documentation/Validation/construction-migration.txt", "PASS: "+count+" Unity JsonUtility / PlayerPrefs migration checks. Both original keys restored in finally.\n");
            }
            finally
            {
                if(hadOld) PlayerPrefs.SetString(oldKey,oldValue); else PlayerPrefs.DeleteKey(oldKey);
                if(hadNew) PlayerPrefs.SetString(newKey,newValue); else PlayerPrefs.DeleteKey(newKey);
                PlayerPrefs.Save();
            }
        }
    }
}
