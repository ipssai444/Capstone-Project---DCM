import codecs

filepath = 'templates/citizen_dashboard.html'
with codecs.open(filepath, 'r', 'utf-8') as f:
    content = f.read()

# We need to replace the entire click listener for .feedback-submit.
# Let's find exactly where it starts.
start_idx = content.find('document.querySelector(".feedback-submit").addEventListener("click"')
end_idx = content.find('function openTrackComplaintModal()')

if start_idx != -1 and end_idx != -1:
    replacement = """document.querySelector(".feedback-submit").addEventListener("click", async () => {
      const comments = document.querySelector(".feedback-comments").value;
      const area = document.getElementById("feedbackArea") ? document.getElementById("feedbackArea").value : '';
      const techBugEl = document.querySelector('input[name="tech_bug"]:checked');
      const techBug = techBugEl ? techBugEl.value : 'no';
      const submitBtn = document.querySelector(".feedback-submit");
      
      submitBtn.disabled = true;
      submitBtn.textContent = 'Submitting...';
      
      try {
          const response = await fetch('/submit-feedback', {
              method: 'POST',
              headers: {
                  'Content-Type': 'application/json',
              },
              body: JSON.stringify({
                  rating: selectedRating,
                  feedbackArea: area,
                  techBug: techBug,
                  comments: comments
              })
          });
          
          const result = await response.json();
          if (result.success) {
              alert('Thank you! Your feedback has been successfully submitted and saved to our database.');
              
              // Clear form
              document.querySelector(".feedback-comments").value = "";
              if(document.getElementById("feedbackArea")) document.getElementById("feedbackArea").selectedIndex = 0;
              if (document.querySelector('input[name="tech_bug"][value="no"]')) document.querySelector('input[name="tech_bug"][value="no"]').checked = true;
              selectedRating = 0;
              updateStars();
              
              // Close Modal
              document.getElementById('feedbackModal').style.display = 'none';
          } else {
              alert('Error submitting feedback: ' + result.error);
          }
      } catch (error) {
          console.error('Error:', error);
          alert('A network error occurred while submitting feedback.');
      } finally {
          submitBtn.disabled = false;
          submitBtn.textContent = 'Submit Feedback';
      }
    });

    """
    new_content = content[:start_idx] + replacement + content[end_idx:]
    with codecs.open(filepath, 'w', 'utf-8') as f:
        f.write(new_content)
    print("JS updating successfully.")
else:
    print("Could not find targets")
