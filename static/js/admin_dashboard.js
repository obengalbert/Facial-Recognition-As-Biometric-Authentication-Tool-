// Admin Dashboard JavaScript

document.addEventListener('DOMContentLoaded', () => {
    const refreshUsersBtn = document.getElementById('refreshUsersBtn');

    if (refreshUsersBtn) {
        refreshUsersBtn.addEventListener('click', async () => {
            try {
                const response = await fetch('/admin/api/get_users');
                const data = await response.json();

                if (data.success) {
                    location.reload();
                } else {
                    alert('Error refreshing users');
                }
            } catch (error) {
                console.error('Error refreshing users:', error);
                alert('An error occurred');
            }
        });
    }
});

