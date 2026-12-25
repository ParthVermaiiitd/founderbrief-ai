package com.parthverma.founderbrief;

import android.os.Bundle;
import android.view.View;
import android.widget.Button;
import android.widget.EditText;
import android.widget.ProgressBar;
import android.widget.TextView;

import androidx.annotation.NonNull;
import androidx.appcompat.app.AppCompatActivity;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.IOException;
import java.util.concurrent.TimeUnit;

import okhttp3.Call;
import okhttp3.Callback;
import okhttp3.MediaType;
import okhttp3.OkHttpClient;
import okhttp3.Request;
import okhttp3.RequestBody;
import okhttp3.Response;

public class MainActivity extends AppCompatActivity {

    private static final MediaType JSON = MediaType.get("application/json; charset=utf-8");
    private final OkHttpClient client = new OkHttpClient.Builder()
            .connectTimeout(20, TimeUnit.SECONDS)
            .readTimeout(30, TimeUnit.SECONDS)
            .build();

    private EditText ideaInput;
    private Button analyzeButton;
    private ProgressBar progressBar;
    private TextView resultText;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        setContentView(R.layout.activity_main);

        ideaInput = findViewById(R.id.ideaInput);
        analyzeButton = findViewById(R.id.analyzeButton);
        progressBar = findViewById(R.id.progressBar);
        resultText = findViewById(R.id.resultText);

        analyzeButton.setOnClickListener(v -> submitIdea());
    }

    private void submitIdea() {
        String idea = ideaInput.getText().toString().trim();
        if (idea.length() < 10) {
            resultText.setText("Please enter at least 10 characters.");
            return;
        }

        setLoading(true);
        try {
            JSONObject payload = new JSONObject();
            payload.put("idea", idea);
            payload.put("stage", "idea");

            RequestBody body = RequestBody.create(payload.toString(), JSON);
            Request request = new Request.Builder()
                    .url(BuildConfig.API_BASE_URL + "/api/analyze")
                    .post(body)
                    .build();

            client.newCall(request).enqueue(new Callback() {
                @Override
                public void onFailure(@NonNull Call call, @NonNull IOException e) {
                    runOnUiThread(() -> {
                        setLoading(false);
                        resultText.setText("Network error: " + e.getMessage());
                    });
                }

                @Override
                public void onResponse(@NonNull Call call, @NonNull Response response) throws IOException {
                    String raw = response.body() != null ? response.body().string() : "";
                    runOnUiThread(() -> {
                        setLoading(false);
                        if (!response.isSuccessful()) {
                            resultText.setText("Server error (" + response.code() + "): " + raw);
                            return;
                        }
                        resultText.setText(formatBrief(raw));
                    });
                }
            });
        } catch (Exception e) {
            setLoading(false);
            resultText.setText("Error building request: " + e.getMessage());
        }
    }

    private String formatBrief(String rawJson) {
        try {
            JSONObject obj = new JSONObject(rawJson);
            StringBuilder sb = new StringBuilder();
            sb.append("PROBLEM:\n").append(obj.optString("problem_statement")).append("\n\n");
            sb.append("TARGET USER:\n").append(obj.optString("target_user")).append("\n\n");
            sb.append("WEEK-1 MVP:\n");
            JSONArray features = obj.optJSONArray("mvp_features");
            if (features != null) {
                for (int i = 0; i < features.length(); i++) {
                    sb.append("• ").append(features.optString(i)).append("\n");
                }
            }
            sb.append("\nGTM FIRST STEP:\n").append(obj.optString("gtm_first_step")).append("\n\n");
            sb.append("TOP RISK:\n").append(obj.optString("top_risk"));
            return sb.toString();
        } catch (Exception e) {
            return rawJson;
        }
    }

    private void setLoading(boolean loading) {
        analyzeButton.setEnabled(!loading);
        progressBar.setVisibility(loading ? View.VISIBLE : View.GONE);
    }
}
