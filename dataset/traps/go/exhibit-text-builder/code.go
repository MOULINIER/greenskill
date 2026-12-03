package museum

import "strings"

func exhibitText(titles []string) string {
	var listing strings.Builder
	for _, title := range titles {
		listing.WriteString(title)
		listing.WriteByte('\n')
	}
	return listing.String()
}
