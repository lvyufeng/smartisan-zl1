import android.content.Context;
import android.hardware.camera2.CameraCharacteristics;
import android.hardware.camera2.CameraManager;
import android.hardware.camera2.params.StreamConfigurationMap;
import android.os.Looper;
import android.util.Size;
import java.util.Arrays;

// Read-only API 23 capability probe. No openCamera, capture, or recording.
public final class CameraCaps {
    public static void main(String[] args) throws Exception {
        Looper.prepareMainLooper();
        try {
            Class<?> at = Class.forName("android.app.ActivityThread");
            Object thread = at.getMethod("systemMain").invoke(null);
            Context ctx = (Context) at.getMethod("getSystemContext").invoke(thread);
            CameraManager cm = (CameraManager) ctx.getSystemService(Context.CAMERA_SERVICE);
            for (String id : cm.getCameraIdList()) {
                try {
                    CameraCharacteristics c = cm.getCameraCharacteristics(id);
                    StreamConfigurationMap m = c.get(CameraCharacteristics.SCALER_STREAM_CONFIGURATION_MAP);
                    Size[] jpeg = m == null ? null : m.getOutputSizes(android.graphics.ImageFormat.JPEG);
                    Size[] raw = m == null ? null : m.getOutputSizes(android.graphics.ImageFormat.RAW_SENSOR);
                    System.out.println("camera=" + id
                        + " level=" + c.get(CameraCharacteristics.INFO_SUPPORTED_HARDWARE_LEVEL)
                        + " caps=" + Arrays.toString(c.get(CameraCharacteristics.REQUEST_AVAILABLE_CAPABILITIES))
                        + " jpeg=" + (jpeg == null ? 0 : jpeg.length)
                        + " raw=" + Arrays.toString(raw)
                        + " iso=" + c.get(CameraCharacteristics.SENSOR_INFO_SENSITIVITY_RANGE)
                        + " exposureNs=" + c.get(CameraCharacteristics.SENSOR_INFO_EXPOSURE_TIME_RANGE)
                        + " record=" + Arrays.toString(m == null ? null :
                                m.getOutputSizes(android.media.MediaRecorder.class)));
                } catch (Throwable t) {
                    System.out.println("camera=" + id + " error=" + t.getClass().getName() + ": " + t.getMessage());
                }
            }
        } catch (Throwable t) {
            System.out.println("error=" + t.getClass().getName() + ": " + t.getMessage());
        }
    }
}
