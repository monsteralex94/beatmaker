use pyo3::prelude::*;
use pyo3::exceptions::PyRuntimeError;
use pythonize::depythonize;

use crate::audio::realtime::AudioEngine;
use crate::song::{SAMPLE_RATE, Song};

#[pyclass]
pub struct Engine {
    engine: AudioEngine
}


#[pymethods]
impl Engine {
    #[new]
    fn new() -> PyResult<Self> {
        let engine = AudioEngine::new().map_err(|e| PyRuntimeError::new_err(e.to_string()))?;
        Ok(Self{engine})
    }

    fn play(&self) {
        self.engine.play();
    }

    fn pause(&self) {
        self.engine.pause();
    }

    fn stop(&self) {
        self.engine.stop();
    }

    fn get_sample_rate(&self) -> f64 {
        SAMPLE_RATE
    }

    fn get_sample_position(&self) -> usize {
        self.engine.get_sample_position()
    }

    fn update_audio(&self, song: &Bound<'_, PyAny>) -> PyResult<()> {
        let song: Song = depythonize(song)?;
        self.engine.store_samples(song.write().map_err(|e| PyRuntimeError::new_err(e.to_string()))?);

        Ok(())
    }
}


pub fn register(
    py: Python<'_>,
    parent: &Bound<'_, PyModule>,
) -> PyResult<()> {
    let realtime = PyModule::new(py, "realtime")?;
    realtime.add_class::<Engine>()?;
    parent.add_submodule(&realtime)?;

    py.import("sys")?
        .getattr("modules")?
        .set_item("beatmaker_backend.realtime", &realtime)?;

    Ok(())
}
