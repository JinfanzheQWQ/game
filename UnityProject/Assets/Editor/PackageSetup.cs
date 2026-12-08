using System;
using System.Linq;
using UnityEditor;
using UnityEditor.PackageManager;
using UnityEditor.PackageManager.Requests;
using UnityEngine;

namespace TribeObserver.EditorTools
{
    public static class PackageSetup
    {
        static AddAndRemoveRequest request;
        static double deadline;

        public static void Install()
        {
            request = Client.AddAndRemove(
                new[] { "com.unity.render-pipelines.universal", "com.unity.inputsystem", "com.unity.modules.animation", "com.unity.modules.imageconversion", "com.unity.modules.screencapture" },
                Array.Empty<string>());
            deadline = EditorApplication.timeSinceStartup + 600;
            EditorApplication.update += Poll;
        }

        static void Poll()
        {
            if (!request.IsCompleted && EditorApplication.timeSinceStartup < deadline) return;
            EditorApplication.update -= Poll;
            if (!request.IsCompleted || request.Status != StatusCode.Success)
            {
                Debug.LogError("[PackageSetup] " + (request.IsCompleted ? request.Error.message : "Package resolution timed out."));
                EditorApplication.Exit(1); return;
            }
            Debug.Log("[PackageSetup] Resolved: " + string.Join(", ", request.Result.Select(p => p.name + "@" + p.version)));
            EditorApplication.Exit(0);
        }
    }
}
