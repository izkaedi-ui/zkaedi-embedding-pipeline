import sys
import pyvista as pv
import vtk
import trimesh

vtk.vtkObject.GlobalWarningDisplayOff()
print("Loading mesh...")
tmesh = trimesh.load(sys.argv[1], process=False, force='mesh')
mesh = pv.wrap(tmesh)

if hasattr(tmesh.visual, 'vertex_colors') and tmesh.visual.vertex_colors is not None:
    mesh.point_data['RGB'] = tmesh.visual.vertex_colors[:, :3] # Only need RGB

print(f"Mesh loaded with {mesh.n_points} points and {mesh.n_cells} faces.")

# Smooth normals
mesh = mesh.compute_normals(cell_normals=False, point_normals=True)

# Create plotter
plotter = pv.Plotter(off_screen=True, window_size=[1920, 1080])

# Add mesh with vertex colors
plotter.add_mesh(
    mesh, 
    scalars='RGB' if 'RGB' in mesh.point_data else None,
    rgb=True if 'RGB' in mesh.point_data else False,
    specular=0.3, 
    specular_power=64, 
    diffuse=0.8,
    ambient=0.3,
    smooth_shading=True
)

plotter.set_background('#05050a')

# Add some nice cyberpunk lighting
plotter.add_light(pv.Light(position=(10, 10, 10), focal_point=(0, 0, 0), color='#ff007f', intensity=1.5))
plotter.add_light(pv.Light(position=(-10, 10, 5), focal_point=(0, 0, 0), color='#00f0ff', intensity=1.0))

out_path = sys.argv[2]
print(f"Rendering 360 views to {out_path}...")

plotter.view_isometric()
plotter.screenshot(out_path.replace('.png', '_isometric.png'))

plotter.view_xz()
plotter.screenshot(out_path.replace('.png', '_front.png'))

plotter.camera.azimuth += 180
plotter.screenshot(out_path.replace('.png', '_back.png'))

plotter.view_yz()
plotter.screenshot(out_path.replace('.png', '_right.png'))

plotter.camera.azimuth += 180
plotter.screenshot(out_path.replace('.png', '_left.png'))

plotter.view_xy()
plotter.screenshot(out_path.replace('.png', '_top.png'))

print("360 degree high fidelity renders complete.")
