import codecs

filepath = 'templates/citizen_dashboard.html'
with codecs.open(filepath, 'r', 'utf-8') as f:
    content = f.read()

target = """    document.querySelector(".feedback-submit").addEventListener("click", () => {
      const comments = document.querySelector(".feedback-comments").value;
      const area = document.getElementById("feedbackArea").value;
      const techBug = document.querySelector('input[name="tech_bug"]:checked').value;
      
      // Simulate submission
      setTimeout(() => {
          alert('Thank you! Your feedback has been successfully submitted and will be reviewed by our team.');
          
          // Clear form
          document.querySelector(".feedback-comments").value = "";
          document.getElementById("feedbackArea").selectedIndex = 0;
          document.querySelector('input[name="tech_bug"][value="no"]').checked = true;
          selectedRating = 0;
          updateStars();
          
          // Close Modal
          document.getElementById('feedbackModal').style.display = 'none';
      }, 300);
    });"""

replacement = """    document.querySelector(".feedback-submit").addEventListener("click", async () => {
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
    });"""

content = content.replace(target, replacement)

with codecs.open(filepath, 'w', 'utf-8') as f:
    f.write(content)

print("JS updating successfully.")
