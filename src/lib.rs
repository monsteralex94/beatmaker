use pyo3::prelude::*;

pub mod song;
pub mod sample;
pub mod audio;

mod api;

#[pymodule]
fn beatmaker_backend(m: &Bound<'_, PyModule>) -> PyResult<()> {
    let py = m.py();
    api::render::register(py, m)?;
    api::realtime::register(py, m)?;

    Ok(())
}