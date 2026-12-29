package android.view.accessibility;
import android.graphics.Rect;
import android.os.Bundle;
import java.util.List;
public class AccessibilityNodeInfo {
    public int getChildCount() { return 0; }
    public AccessibilityNodeInfo getChild(int index) { return null; }
    public AccessibilityNodeInfo getParent() { return null; }
    public CharSequence getText() { return null; }
    public CharSequence getContentDescription() { return null; }
    public CharSequence getClassName() { return null; }
    public CharSequence getPackageName() { return null; }
    public String getViewIdResourceName() { return null; }
    public void getBoundsInScreen(Rect bounds) {}
    public boolean isClickable() { return false; }
    public boolean isVisibleToUser() { return false; }
    public boolean performAction(int action) { return false; }
    public boolean performAction(int action, Bundle arguments) { return false; }
    public List<AccessibilityNodeInfo> findAccessibilityNodeInfosByViewId(String id) { return null; }
}
