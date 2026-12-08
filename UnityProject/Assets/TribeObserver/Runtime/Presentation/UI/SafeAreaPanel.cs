using UnityEngine;
namespace TribeObserver {
    [RequireComponent(typeof(RectTransform))]
    public sealed class SafeAreaPanel : MonoBehaviour {
        Rect previous;Vector2Int screen;
        void Update() {
            var r=Screen.safeArea;var size=new Vector2Int(Screen.width,Screen.height);
            if(r==previous && screen==size || size.x==0 || size.y==0)return;
            previous=r;screen=size;var t=(RectTransform)transform;
            t.anchorMin=new Vector2(r.xMin/size.x,r.yMin/size.y);t.anchorMax=new Vector2(r.xMax/size.x,r.yMax/size.y);t.offsetMin=t.offsetMax=Vector2.zero;
        }
    }
}
