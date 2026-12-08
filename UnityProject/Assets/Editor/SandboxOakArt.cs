using System;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;

namespace TribeObserver.EditorTools
{
    /// <summary>Imports the reviewed oak candidate without regenerating terrain or UI.</summary>
    public static class SandboxOakArt
    {
        const string Root = "Assets/TribeObserver/Art/Oak003";
        public static void Apply()
        {
            AssetDatabase.Refresh();
            var scene = EditorSceneManager.OpenScene("Assets/TribeObserver/Scenes/Wilderness.unity");
            Configure(UnityEngine.Object.FindObjectOfType<WorldResourcePresenter>());
            EditorSceneManager.SaveScene(scene);
            AssetDatabase.SaveAssets();
            Debug.Log("[OakArt] Oak candidate imported: 2700 / 592 / 154 triangles; tree material separated from harvest props.");
        }

        public static void Configure(WorldResourcePresenter presenter)
        {
            if (!presenter) throw new InvalidOperationException("Resource presenter is missing.");
            var texturePath = Root + "/T_OakAtlas.png";
            var importer = (TextureImporter)AssetImporter.GetAtPath(texturePath);
            if (!importer) throw new InvalidOperationException("Oak atlas is missing.");
            importer.sRGBTexture = true; importer.alphaSource = TextureImporterAlphaSource.FromInput;
            importer.alphaIsTransparency = true; importer.mipmapEnabled = true;
            importer.mipMapsPreserveCoverage = true; importer.alphaTestReferenceValue = .45f;
            importer.maxTextureSize = 512; importer.wrapMode = TextureWrapMode.Clamp;
            importer.filterMode = FilterMode.Trilinear; importer.anisoLevel = 2;
            importer.SaveAndReimport();
            var materialPath = Root + "/Oak.mat";
            var material = AssetDatabase.LoadAssetAtPath<Material>(materialPath);
            if (!material)
            {
                material = new Material(Shader.Find("Universal Render Pipeline/Lit"));
                AssetDatabase.CreateAsset(material, materialPath);
            }
            material.SetTexture("_BaseMap", AssetDatabase.LoadAssetAtPath<Texture2D>(texturePath));
            material.SetColor("_BaseColor", Color.white); material.SetFloat("_Smoothness", .05f);
            material.SetFloat("_Metallic", 0); material.SetFloat("_Surface", 0);
            material.SetFloat("_AlphaClip", 1); material.SetFloat("_Cutoff", .45f);
            material.SetFloat("_Cull", (float)CullMode.Off);
            material.EnableKeyword("_ALPHATEST_ON"); material.SetOverrideTag("RenderType", "TransparentCutout");
            material.renderQueue = (int)RenderQueue.AlphaTest; material.enableInstancing = true;
            EditorUtility.SetDirty(material);
            var serialized = new SerializedObject(presenter);
            Assign(serialized, "standingTree", LoadMesh("Oak"));
            Assign(serialized, "standingTreeMiddle", LoadMesh("OakMiddle"));
            Assign(serialized, "standingTreeFar", LoadMesh("OakFar"));
            Assign(serialized, "treeMaterial", material);
            serialized.FindProperty("nearScreenHeight").floatValue = .10f;
            serialized.FindProperty("middleScreenHeight").floatValue = .035f;
            serialized.ApplyModifiedPropertiesWithoutUndo();
        }

        static void Assign(SerializedObject target, string property, UnityEngine.Object value) =>
            target.FindProperty(property).objectReferenceValue = value;

        static Mesh LoadMesh(string name)
        {
            var path = Root + "/" + name + ".fbx";
            var importer = (ModelImporter)AssetImporter.GetAtPath(path);
            importer.globalScale = 1; importer.importAnimation = false;
            importer.importNormals = ModelImporterNormals.Import;
            importer.importTangents = ModelImporterTangents.CalculateMikk;
            importer.materialImportMode = ModelImporterMaterialImportMode.None;
            importer.SaveAndReimport();
            var root = AssetDatabase.LoadAssetAtPath<GameObject>(path);
            var filter = root.GetComponentInChildren<MeshFilter>();
            if (!filter || !filter.sharedMesh) throw new InvalidOperationException("Missing mesh " + path);
            var mesh = filter.sharedMesh;
            if (mesh.bounds.size.y < 4 || mesh.bounds.size.y > 5) throw new InvalidOperationException("Incorrect oak scale or axes: " + mesh.bounds);
            return mesh;
        }
    }
}
