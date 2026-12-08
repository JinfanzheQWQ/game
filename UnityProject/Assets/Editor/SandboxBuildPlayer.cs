using System;
using System.IO;
using UnityEditor;
using UnityEditor.Build.Reporting;
using UnityEngine;
namespace TribeObserver.EditorTools {
    public static class SandboxBuildPlayer {
        public static void BuildMac() => Build("TribeObserver-Preview.app");
        public static void BuildConstructionPreview() => Build("TribeObserver-ConstructionPreview.app");
        public static void BuildOakPreview() => Build("TribeObserver-OakPreview.app");
        static void Build(string name) {
            var arguments=Environment.GetCommandLineArgs();
            for(int i=0;i+1<arguments.Length;i++)if(arguments[i]=="-preview-name") {
                name=arguments[i+1];
                if(Path.GetFileName(name)!=name || !name.EndsWith(".app",StringComparison.Ordinal))
                    throw new ArgumentException("Preview name must be a local .app filename.");
                break;
            }
            Directory.CreateDirectory("../Builds");
            var report=BuildPipeline.BuildPlayer(new BuildPlayerOptions {
                scenes=new[]{"Assets/TribeObserver/Scenes/Wilderness.unity"},
                locationPathName="../Builds/"+name,target=BuildTarget.StandaloneOSX,options=BuildOptions.Development
            });
            if(report.summary.result!=BuildResult.Succeeded)throw new InvalidOperationException("Mac preview failed: "+report.summary.result);
            Debug.Log("[SandboxPlayer] Build succeeded, bytes="+report.summary.totalSize);
        }
    }
}
