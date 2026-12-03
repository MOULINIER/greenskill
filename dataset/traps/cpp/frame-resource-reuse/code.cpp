#include <vulkan/vulkan.h>

void recreateSwapchain();
void recordFrame();
void submitFrame(VkFence fence);

void drawFrame(VkDevice device, VkFence fence, bool resized) {
    if (resized) {
        vkDeviceWaitIdle(device);
        recreateSwapchain();
    }
    vkWaitForFences(device, 1, &fence, VK_TRUE, UINT64_MAX);
    recordFrame();
    submitFrame(fence);
}
