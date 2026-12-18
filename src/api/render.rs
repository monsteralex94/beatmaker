use pyo3::prelude::*;
use pyo3::exceptions::PyRuntimeError;

use pythonize::depythonize;

use crate::song::Song;
use crate::audio::render;


#[pyfunction]
pub fn write_wav(song: &Bound<'_, PyAny>, path: &str) -> PyResult<()> {
    let song: Song = depythonize(song)?;
    let audio: Vec<(f32, f32)> = song.write().map_err(|e| PyRuntimeError::new_err(e.to_string()))?;
    render::write_wav(path, &audio).map_err(|e| PyRuntimeError::new_err(e.to_string()))?;

    Ok(())
}


pub fn register(
    py: Python<'_>,
    parent: &Bound<'_, PyModule>,
) -> PyResult<()> {
    let render = PyModule::new(py, "render")?;
    render.add_function(wrap_pyfunction!(write_wav, &render)?)?;
    parent.add_submodule(&render)?;

    py.import("sys")?
        .getattr("modules")?
        .set_item("beatmaker_backend.render", &render)?;

    Ok(())
}
