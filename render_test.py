import trimesh
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

mesh = trimesh.load('C:/temp_ai_gen/a_towering_high-tech_24e8c8.obj')
fig = plt.figure(figsize=(10, 10))
ax = fig.add_subplot(111, projection='3d')
ax.plot_trisurf(mesh.vertices[:, 0], mesh.vertices[:,1], mesh.vertices[:,2], triangles=mesh.faces, cmap='viridis', linewidth=0.2)
ax.axis('off')
ax.set_title("Shap-E Generative Output: Cyber Skyscraper")
plt.savefig('C:/Users/zkaed/.gemini/antigravity-ide/brain/39e0d7a8-2509-4861-aa2d-88aa4578c1c1/skyscraper_render.png', dpi=300)
print("Saved render successfully.")
