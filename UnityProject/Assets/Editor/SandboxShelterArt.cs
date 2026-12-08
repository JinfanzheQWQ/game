using System;
using System.IO;
using System.Text;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;

namespace TribeObserver.EditorTools
{
    /// <summary>Repeatable import of the accepted shelter, without rebuilding the world or HUD.</summary>
    public static class SandboxShelterArt
    {
        const string Root = "Assets/TribeObserver/Art/Shelter001";
        public static void ValidateInPlay()
        {
            Apply();
            SandboxPlayCheck.Run();
        }
        public static void Apply()
        {
            AssetDatabase.Refresh();
            var scene = EditorSceneManager.OpenScene("Assets/TribeObserver/Scenes/Wilderness.unity");
            var presenter = UnityEngine.Object.FindObjectOfType<WorldPresenter>();
            if (!presenter) throw new InvalidOperationException("World presenter is missing.");
            var construction = presenter.GetComponent<WorldConstructionPresenter>();
            if (!construction) construction = presenter.gameObject.AddComponent<WorldConstructionPresenter>();
            Configure(construction);
            EditorSceneManager.SaveScene(scene);
            AssetDatabase.SaveAssets();
            Debug.Log("[ShelterArt] Four stages, two LODs and delivered timber connected.");
        }

        public static void Configure(WorldConstructionPresenter presenter)
        {
            if (!presenter) throw new InvalidOperationException("Construction presenter is missing.");
            Texture("T_ShelterAtlas", 1024, false);
            Texture("T_ShelterNormal", 512, true);
            Texture("T_ShelterMetallicSmoothness", 512, false, false);
            var materialPath = Root + "/Shelter.mat";
            var material = AssetDatabase.LoadAssetAtPath<Material>(materialPath);
            if (!material)
            {
                var shader = Shader.Find("Universal Render Pipeline/Lit");
                if (!shader) throw new InvalidOperationException("URP Lit is missing.");
                material = new Material(shader);
                AssetDatabase.CreateAsset(material, materialPath);
            }
            material.SetTexture("_BaseMap", AssetDatabase.LoadAssetAtPath<Texture2D>(Root + "/T_ShelterAtlas.png"));
            material.SetTexture("_BumpMap", AssetDatabase.LoadAssetAtPath<Texture2D>(Root + "/T_ShelterNormal.png"));
            material.SetTexture("_MetallicGlossMap", AssetDatabase.LoadAssetAtPath<Texture2D>(Root + "/T_ShelterMetallicSmoothness.png"));
            material.SetColor("_BaseColor", Color.white);
            material.SetFloat("_BumpScale", .65f);
            material.SetFloat("_Smoothness", 1f);
            material.SetFloat("_Metallic", 0);
            material.SetFloat("_Surface", 0);
            material.SetFloat("_Cull", (float)CullMode.Off);
            material.EnableKeyword("_NORMALMAP");
            material.EnableKeyword("_METALLICSPECGLOSSMAP");
            material.enableInstancing = true;
            EditorUtility.SetDirty(material);
            var report = new StringBuilder("Unity 2022.3 import: axis witnesses, scale, mesh attributes\n");
            var serialized = new SerializedObject(presenter);
            for (int stage = 0; stage < 4; stage++)
            {
                serialized.FindProperty("stageMeshes").GetArrayElementAtIndex(stage).objectReferenceValue = ImportMesh("Shelter" + stage, report);
                serialized.FindProperty("distantStageMeshes").GetArrayElementAtIndex(stage).objectReferenceValue = ImportMesh("Shelter" + stage + "Far", report);
            }
            serialized.FindProperty("deliveredTimberMesh").objectReferenceValue = ImportMesh("ShelterTimber", report);
            serialized.FindProperty("shelterMaterial").objectReferenceValue = material;
            serialized.ApplyModifiedPropertiesWithoutUndo();
            Directory.CreateDirectory("../Documentation/Validation/ShelterIntegration");
            File.WriteAllText("../Documentation/Validation/ShelterIntegration/import.txt", report.ToString());
        }

        static void Texture(string name, int size, bool normal, bool color = true)
        {
            var importer = (TextureImporter)AssetImporter.GetAtPath(Root + "/" + name + ".png");
            if (!importer) throw new InvalidOperationException("Missing shelter texture: " + name);
            importer.textureType = normal ? TextureImporterType.NormalMap : TextureImporterType.Default;
            importer.sRGBTexture = color && !normal;
            importer.maxTextureSize = size;
            importer.mipmapEnabled = true;
            importer.wrapMode = TextureWrapMode.Clamp;
            importer.filterMode = FilterMode.Trilinear;
            importer.anisoLevel = 2;
            importer.SaveAndReimport();
        }

        static Mesh ImportMesh(string name, StringBuilder report)
        {
            string path = Root + "/" + name + ".fbx";
            var importer = (ModelImporter)AssetImporter.GetAtPath(path);
            if (!importer) throw new InvalidOperationException("Missing shelter FBX: " + name);
            importer.globalScale = 1;
            importer.bakeAxisConversion = true;
            importer.importAnimation = false;
            importer.importNormals = ModelImporterNormals.Import;
            importer.importTangents = ModelImporterTangents.CalculateMikk;
            importer.materialImportMode = ModelImporterMaterialImportMode.None;
            importer.isReadable = true;
            importer.SaveAndReimport();
            var root = AssetDatabase.LoadAssetAtPath<GameObject>(path);
            var filter = root.GetComponentInChildren<MeshFilter>();
            Transform front = null, up = null;
            foreach (var transform in root.GetComponentsInChildren<Transform>())
            {
                if (transform.name == "FrontAxis") front = transform;
                if (transform.name == "UpAxis") up = transform;
            }
            if (!filter || !front || !up) throw new InvalidOperationException("Missing mesh/axis witnesses: " + name);
            var origin = filter.transform.position;
            var frontVector = (front.position - origin).normalized;
            var upVector = (up.position - origin).normalized;
            // Canonical runtime meshes face +Z. Bake the actual importer transform once, outside runtime.
            var canonical = Matrix4x4.Rotate(Quaternion.Inverse(Quaternion.LookRotation(frontVector, upVector))) *
                Matrix4x4.Translate(-origin) * filter.transform.localToWorldMatrix;
            var mesh = UnityEngine.Object.Instantiate(filter.sharedMesh);
            mesh.name = name;
            var vertices = mesh.vertices;
            var normals = mesh.normals;
            var tangents = mesh.tangents;
            var normalMatrix = canonical.inverse.transpose;
            for (int i = 0; i < vertices.Length; i++) vertices[i] = canonical.MultiplyPoint3x4(vertices[i]);
            for (int i = 0; i < normals.Length; i++) normals[i] = normalMatrix.MultiplyVector(normals[i]).normalized;
            float handedness = canonical.determinant < 0 ? -1 : 1;
            for (int i = 0; i < tangents.Length; i++)
            {
                Vector3 direction = canonical.MultiplyVector(tangents[i]).normalized;
                tangents[i] = new Vector4(direction.x, direction.y, direction.z, tangents[i].w * handedness);
            }
            if (handedness < 0)
            {
                var indices = mesh.triangles;
                for (int i = 0; i < indices.Length; i += 3)
                { int swap = indices[i + 1]; indices[i + 1] = indices[i + 2]; indices[i + 2] = swap; }
                mesh.triangles = indices;
            }
            mesh.vertices = vertices; mesh.normals = normals; mesh.tangents = tangents; mesh.RecalculateBounds();
            if (mesh.subMeshCount != 1 || normals.Length != vertices.Length || tangents.Length != vertices.Length ||
                Mathf.Abs(mesh.bounds.min.y) > .01f || (name == "Shelter3" && (mesh.bounds.size.y < 3 || mesh.bounds.size.y > 3.6f)))
                throw new InvalidOperationException("Invalid shelter scale, pivot or attributes: " + name + " " + mesh.bounds);
            string meshPath = Root + "/" + name + ".asset";
            var existing = AssetDatabase.LoadAssetAtPath<Mesh>(meshPath);
            if (existing) { EditorUtility.CopySerialized(mesh, existing); UnityEngine.Object.DestroyImmediate(mesh); mesh = existing; }
            else AssetDatabase.CreateAsset(mesh, meshPath);
            EditorUtility.SetDirty(mesh);
            report.AppendLine($"PASS {name}: {mesh.triangles.Length / 3} triangles, {mesh.vertexCount} vertices, bounds={mesh.bounds}, importedFront={frontVector}, importedUp={upVector}, runtimeFront=+Z");
            return mesh;
        }
    }
}
