use cpal::traits::{DeviceTrait, HostTrait, StreamTrait};

use arc_swap::ArcSwap;
use std::sync::{
    Arc, atomic::{AtomicBool, AtomicU8, AtomicUsize, Ordering},
};

use thiserror::Error;

use crate::song;

#[derive(Debug, Error)]
pub enum AudioError {
    #[error("No output device found")] NoOutputDeviceError,
    #[error("Audio configuation error: {0}")] ConfigError(String),
    #[error("Audio stream error: {0}")] StreamError(String)

}

#[repr(u8)]
pub enum AudioTrigger {
    None = 0,
    Play = 1,
    Pause = 2,
    Stop = 3,
}

pub struct AudioEngine {
    stream: cpal::Stream,
    samples: Arc<ArcSwap<Vec<(f32, f32)>>>,
    sample_position: Arc<AtomicUsize>,
    playing: Arc<AtomicBool>,
    trigger: Arc<AtomicU8>,
}

impl AudioEngine {
    pub fn new() -> Result<Self, AudioError> {
        let samples: Arc<ArcSwap<Vec<(f32, f32)>>> = Arc::new(ArcSwap::from_pointee(Vec::new()));

        let host = cpal::default_host();

        let device = host
            .default_output_device()
            .ok_or(AudioError::NoOutputDeviceError)?;

        let supported = device
            .default_output_config()
            .map_err(|e| AudioError::ConfigError(e.to_string()))?;

        if supported.sample_format() != cpal::SampleFormat::F32 {
            return Err(AudioError::StreamError(
                "This example requires an f32 output device".to_string()
            ));
        }

        let output_rate = supported.sample_rate();
        let channels = supported.channels() as usize;
        let config = supported.config();

        let sample_position = Arc::new(AtomicUsize::new(0));
        let playing = Arc::new(AtomicBool::new(false));
        let trigger = Arc::new(AtomicU8::new(0));

        let callback_samples = samples.clone();
        let callback_sample_position = sample_position.clone();
        let callback_playing = playing.clone();
        let callback_trigger = trigger.clone();

        let mut position = 0.0f64;

        let stream = device.build_output_stream(
            config,
            move |output: &mut [f32], _| {
                let samples = callback_samples.load();

                for frame in output.chunks_mut(channels) {
                    match callback_trigger.swap(0, Ordering::Relaxed) {
                        0 => {},
                        1 => {
                            callback_playing.store(true, Ordering::Relaxed);
                        },
                        2 => {
                            callback_playing.store(false, Ordering::Relaxed);
                        }
                        3 => {
                            callback_playing.store(false, Ordering::Relaxed);
                            position = 0.0;
                        }
                        _ => {}
                    }

                    let (left, right) = if callback_playing.load(Ordering::Relaxed) {
                        let index = position as usize;

                        if index < samples.len() {
                            let sample = samples[index];
                            position += song::SAMPLE_RATE as f64 / output_rate as f64;
                            callback_sample_position.store(index, Ordering::Relaxed);
                            sample
                        } else {
                            callback_playing.store(false, Ordering::Relaxed);
                            (0.0, 0.0)
                        }
                    } else {
                        (0.0, 0.0)
                    };

                    for (channel_index, channel) in frame.iter_mut().enumerate() {
                        *channel = match channel_index {
                            0 => left,
                            1 => right,
                            _ => 0.0,
                        }
                    }
                }
            },
            |err| eprintln!("Audio error: {err}"),
            None,
        ).map_err(|e| AudioError::StreamError(e.to_string()))?;


        stream.play()
            .map_err(|e| AudioError::StreamError(e.to_string()))?;

        Ok(Self {
            stream,
            sample_position,
            samples,
            playing,
            trigger,
        })
    }

    pub fn play(&self) {
        self.trigger.store(AudioTrigger::Play as u8, Ordering::Relaxed);
    }

    pub fn pause(&self) {
        self.trigger.store(AudioTrigger::Pause as u8, Ordering::Relaxed);
    }

    pub fn stop(&self) {
        self.trigger.store(AudioTrigger::Stop as u8, Ordering::Relaxed);
    }

    pub fn is_playing(&self) -> bool {
        self.playing.load(Ordering::Relaxed)
    }

    pub fn get_sample_position(&self) -> usize {
        self.sample_position.load(Ordering::Relaxed)
    }

    pub fn store_samples(&self, new_samples: Vec<(f32, f32)>) {
        self.samples.store(Arc::new(new_samples));
    }
}
