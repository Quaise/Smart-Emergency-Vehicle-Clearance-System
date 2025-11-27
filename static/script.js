document.addEventListener('DOMContentLoaded', () => {
    const videoInput = document.getElementById('videoInput');
    const originalVideo = document.getElementById('originalVideo');
    const processedVideo = document.getElementById('processedVideo');
    const originalLabel = document.getElementById('originalLabel');
    const processedLabel = document.getElementById('processedLabel');
    const loading = document.getElementById('loading');
    const loadingSpinner = document.querySelector('.loading-spinner');
    const loadingText = document.querySelector('.loading-text');

    // Add file name display
    const fileNameDisplay = document.createElement('div');
    fileNameDisplay.className = 'file-name';
    videoInput.parentNode.appendChild(fileNameDisplay);

    // Function to sync videos
    function syncVideos() {
        if (Math.abs(originalVideo.currentTime - processedVideo.currentTime) > 0.1) {
            processedVideo.currentTime = originalVideo.currentTime;
        }
    }

    // Handle video ended event to ensure smooth looping
    originalVideo.addEventListener('ended', () => {
        originalVideo.play();
    });

    processedVideo.addEventListener('ended', () => {
        processedVideo.play();
    });

    // Add event listeners for video synchronization
    originalVideo.addEventListener('play', () => {
        processedVideo.play();
    });

    originalVideo.addEventListener('pause', () => {
        processedVideo.pause();
    });

    // Use requestAnimationFrame for smoother sync
    let isSyncing = false;
    function syncLoop() {
        if (!isSyncing) {
            isSyncing = true;
            syncVideos();
            isSyncing = false;
        }
        requestAnimationFrame(syncLoop);
    }
    syncLoop();

    videoInput.addEventListener('change', function() {
        const file = this.files[0];
        if (file) {
            // Show file name
            fileNameDisplay.textContent = `Selected: ${file.name}`;
            fileNameDisplay.style.display = 'block';

            const formData = new FormData();
            formData.append('video', file);

            // Hide videos and show loading
            hideVideos();
            showLoading();

            // Simulate progress for better UX
            let progress = 0;
            const progressInterval = setInterval(() => {
                progress += 5;
                loadingText.textContent = `Processing video... ${Math.min(progress, 90)}%`;
                if (progress >= 90) clearInterval(progressInterval);
            }, 500);

            fetch('/upload', {
                method: 'POST',
                body: formData
            })
            .then(response => response.json())
            .then(data => {
                clearInterval(progressInterval);
                hideLoading();
                
                if (data.processed_video_url) {
                    loadingText.textContent = 'Processing complete!';
                    setTimeout(() => {
                        showVideos(file, data.processed_video_url);
                    }, 500);
                } else {
                    showError('Processing failed: ' + data.error);
                }
            })
            .catch(err => {
                clearInterval(progressInterval);
                hideLoading();
                showError('Upload error: ' + err.message);
            });
        }
    });

    function hideVideos() {
        originalVideo.style.display = 'none';
        processedVideo.style.display = 'none';
        originalLabel.style.display = 'none';
        processedLabel.style.display = 'none';
    }

    function showVideos(file, processedUrl) {
        const originalURL = URL.createObjectURL(file);
        originalVideo.src = originalURL;
        processedVideo.src = processedUrl;

        // Add fade-in animation
        [originalVideo, processedVideo, originalLabel, processedLabel].forEach(element => {
            element.style.opacity = '0';
            element.style.display = 'block';
            setTimeout(() => {
                element.style.transition = 'opacity 0.5s ease';
                element.style.opacity = '1';
            }, 100);
        });

        // Ensure videos are loaded before playing
        let videosLoaded = 0;
        const onVideoLoaded = () => {
            videosLoaded++;
            if (videosLoaded === 2) {
                // Start both videos
                Promise.all([
                    originalVideo.play(),
                    processedVideo.play()
                ]).catch(e => console.log('Playback error:', e));
            }
        };

        originalVideo.addEventListener('loadedmetadata', onVideoLoaded);
        processedVideo.addEventListener('loadedmetadata', onVideoLoaded);
    }

    function showLoading() {
        loading.style.display = 'block';
        loadingSpinner.style.display = 'block';
        loadingText.textContent = 'Processing video... 0%';
    }

    function hideLoading() {
        loading.style.display = 'none';
        loadingSpinner.style.display = 'none';
    }

    function showError(message) {
        const errorDiv = document.createElement('div');
        errorDiv.className = 'error-message';
        errorDiv.textContent = message;
        document.querySelector('.container').appendChild(errorDiv);
        
        setTimeout(() => {
            errorDiv.style.opacity = '0';
            setTimeout(() => errorDiv.remove(), 500);
        }, 3000);
    }
}); 